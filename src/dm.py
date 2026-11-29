"""Dialogue manager: NLU -> state tracker -> policy (tools / retrieval) -> NLG.

Short-term memory strategies (Task 2), all with the state tracker on:
    full     every previous exchange goes into the prompt
    trim     only the last k = WINDOW_K exchanges
    summary  a rolling summary (second LLM call, call_type="summary") plus the last 2 exchanges

NLG: templates for everything the task flow must get exactly right (slot questions, clarification,
confirmation summary, booking result, tool results, forget); the LLM for KB answers, recall and open turns.
"""
import datetime as dt
import re

import nlu
import tokens
from config import CONTEXT_WINDOW, SKILLS_DIR, WINDOW_K
from db import book_slot, get_ticket, location_hours, validate_booking
from llm import MAX_REPLY, OPEN, TASK, chat
from retriever import search_kb
from state import DialogueState

FALLBACK = ("I couldn't find that in the IT knowledge base or in what you've told me. "
            "I can raise a ticket for the service desk if you'd like.")
SLOT_QUESTIONS = {
    "slot_type": "What is the visit for: REPAIR, HANDOVER, SETUP or QUICK?",
    "location": "Which tech bar should I book: BLR-TB1 (Bengaluru), CHN-TB2 (Chennai) or HYD-TB3 (Hyderabad)?",
    "date": "Which date would you like? I can book up to 14 days ahead.",
    "time": "What time would suit you?",
}
SUMMARY_PROMPT = ("Update the running summary of an IT helpdesk conversation. Keep every user fact "
                  "(name, IDs, site, devices, preferences), every decision, booking, complaint and code "
                  "mentioned, with turn numbers. Drop greetings and small talk. Max 120 words.\n\n"
                  "Current summary:\n{summary}\n\nNew exchange (turn {turn}):\nUser: {user}\nAssistant: {bot}\n\n"
                  "Updated summary:")


def load_skill(prefix: str) -> tuple[str, str]:
    """Procedural memory: load the highest version of skills/<prefix>.vN.md at run time."""
    files = sorted(SKILLS_DIR.glob(f"{prefix}.v*.md"), key=lambda p: int(re.search(r"\.v(\d+)\.md$", p.name).group(1)))
    return files[-1].name, files[-1].read_text(encoding="utf-8")


def n_tokens(messages: list[dict]) -> int:
    return sum(tokens.count(m["content"]) + 4 for m in messages)


class RecallBot:
    def __init__(self, strategy: str, *, user: str, session: str, today: str, run_id: str):
        assert strategy in ("full", "trim", "summary")
        self.strategy, self.user, self.session, self.run_id = strategy, user, session, run_id
        self.today = dt.date.fromisoformat(today)
        self.state = DialogueState()
        self.history: list[dict] = []        # {"turn", "user", "bot"}
        self.summary = ""
        self.summarised_upto = 0             # last turn folded into the summary
        self.prompt_file, self.system_prompt = load_skill("system_prompt")
        self.task_file, self.task_steps = load_skill("book_slot_steps")

    # ---- short-term memory ----------------------------------------------------------
    def window(self) -> list[dict]:
        if self.strategy == "full":
            return list(self.history)
        if self.strategy == "trim":
            return self.history[-WINDOW_K:]
        return self.history[-2:]

    def history_messages(self, exchanges: list[dict]) -> list[dict]:
        msgs = []
        for h in exchanges:
            msgs += [{"role": "user", "content": h["user"]}, {"role": "assistant", "content": h["bot"]}]
        return msgs

    def build_prompt(self, user_content: str, extra_system: str = "", use_history: bool = True):
        """Assemble the prompt and enforce the token budget: CONTEXT_WINDOW - MAX_REPLY.
        Oldest history exchanges are cut first; the cut turns are reported in the trace."""
        system = (self.system_prompt + f"\n\nToday is {self.today.isoformat()}. User id: {self.user}.\n"
                  f"Dialogue state: {self.state_line()}" + (f"\n\n{extra_system}" if extra_system else ""))
        head = [{"role": "system", "content": system}]
        if self.strategy == "summary" and self.summary and use_history:
            head.append({"role": "system", "content": "Conversation summary so far:\n" + self.summary})
        exchanges = self.window() if use_history else []
        tail = [{"role": "user", "content": user_content}]
        cut = []
        budget = CONTEXT_WINDOW - MAX_REPLY
        while exchanges and n_tokens(head + self.history_messages(exchanges) + tail) > budget:
            cut.append(exchanges.pop(0)["turn"])
        msgs = head + self.history_messages(exchanges) + tail
        return msgs, {"history_turns": [h["turn"] for h in exchanges], "cut_turns": cut,
                      "prompt_tokens_est": n_tokens(msgs)}

    def state_line(self) -> str:
        s = self.state
        parts = [f"task={s.active_task}", f"slots={s.slots}", f"awaiting_confirmation={s.awaiting_confirmation}"]
        if s.last_booking:
            parts.append(f"last_booking={s.last_booking}")
        if s.last_code:
            parts.append(f"last_code={s.last_code}")
        return "; ".join(parts)

    def ctx(self) -> dict:
        return {"config": self.strategy, "user": self.user, "session": self.session, "turn": self.state.turn}

    # ---- main loop -------------------------------------------------------------------
    def handle(self, turn: int, text: str) -> dict:
        parsed = nlu.parse(text, self.state, self.today)
        self.state.update(turn, parsed)
        trace = {"turn": turn, "user": text, "intent": parsed["intent"], "entities": parsed["entities"]}
        intent = parsed["intent"]
        handler = {
            "confirm_yes": self.do_confirm, "confirm_no": self.do_reject,
            "book_slot": self.do_booking, "provide_slot": self.do_booking,
            "followup": self.do_followup, "kb_question": self.do_kb,
            "recall_question": self.do_recall, "forget": self.do_forget,
            "ticket_status": self.do_ticket_status, "out_of_scope": self.do_out_of_scope,
        }.get(intent, self.do_open)
        reply, info = handler(text, parsed["entities"])
        trace.update(info)
        trace["reply"] = reply
        trace["state"] = self.state.snapshot()
        self.history.append({"turn": turn, "user": text, "bot": reply})
        if self.strategy == "summary":
            self.fold_summary()
        return trace

    # ---- task: book_slot -------------------------------------------------------------
    def do_booking(self, text, ent):
        s = self.state
        info = {"action": "book_slot.step"}
        if not s.slots.get("location"):
            # Slot filling from the visible short-term memory only (strategy-dependent).
            seen = " ".join(h["user"] for h in self.window()) + " " + self.summary
            if loc := nlu.find_location(seen):
                s.slots["location"] = loc
                in_window = nlu.find_location(" ".join(h["user"] for h in self.window()))
                info["location_from"] = "history" if in_window else "summary"
        if "vague_time" in ent and not s.slots.get("time"):
            s.pending_clarification = "time"
            hours = location_hours(s.slots["location"]) if s.slots.get("location") else None
            span = f" ({s.slots['location']} is open {hours['weekday_open']}-{hours['weekday_close']} on weekdays)" if hours else ""
            info["action"] = "book_slot.clarify"
            return (f"\"{text.strip(' .!')}\" could mean several times{span}. "
                    "Which exact time should I book, for example 14:00, 15:00 or 16:00?"), info
        if s.slots.get("ticket_id"):
            t = get_ticket(s.slots["ticket_id"], user=self.user, ctx=self.ctx())
            info["get_ticket"] = t
            if not t:
                bad = s.slots.pop("ticket_id")
                info["action"] = "book_slot.bad_ticket"
                return f"I couldn't find ticket {bad} under your account. Could you check the number?", info
        if s.slots.get("location") and s.slots.get("date"):
            err = validate_booking(s.slots["location"], s.slots["date"], s.slots.get("time"),
                                   s.slots.get("slot_type", "REPAIR"), self.today.isoformat())
            if err:
                s.slots.pop("date", None)
                s.slots.pop("time", None)
                info["action"] = "book_slot.invalid"
                return f"{err} Which other date would suit you?", info
        missing = s.missing_slots()
        if missing:
            info["asked_slot"] = missing[0]
            prefix = f"I'll use {s.slots['location']}. " if missing[0] != "location" and s.slots.get("location") and \
                info.get("location_from") else ""
            return prefix + SLOT_QUESTIONS[missing[0]], info
        s.awaiting_confirmation = True
        info["action"] = "book_slot.confirm_request"
        sl = s.slots
        return ("Here is the booking:\n"
                f"location: {sl['location']}\ndate: {sl['date']}\ntime: {sl['time']}\n"
                f"slot_type: {sl['slot_type']}\nticket_id: {sl.get('ticket_id', '-')}\n"
                "Shall I book this? (yes/no)"), info

    def do_confirm(self, text, ent):
        s = self.state
        sl = dict(s.slots)
        ref = book_slot(sl["location"], sl["date"], sl["time"], sl["slot_type"], sl.get("ticket_id"),
                        user=self.user, ctx=self.ctx(), run_id=self.run_id)
        s.finish_booking(ref)
        return (f"Booked. Your reference is {ref}: {sl['slot_type']} at {sl['location']} on {sl['date']} "
                f"at {sl['time']}. Bring your laptop, charger and badge."), {"action": "book_slot.write", "booking_ref": ref}

    def do_reject(self, text, ent):
        self.state.awaiting_confirmation = False
        return "No problem, nothing has been booked. What would you like to change?", {"action": "book_slot.rejected"}

    # ---- follow-ups resolved from the dialogue state ----------------------------------
    def do_followup(self, text, ent):
        s = self.state
        if ent.get("code_fragment") and s.last_code_family:
            code = f"{s.last_code_family}-{ent['code_fragment']}"
            query = s.last_query.replace(s.last_code, code) if s.last_query and s.last_code and s.last_code in s.last_query \
                else f"What does {code} mean?"
            s.last_code = code
            reply, info = self.kb_answer(query)
            info.update(action="followup.code", resolved_query=query)
            return reply, info
        booking = s.slots if s.active_task else (s.last_booking or {})
        if ent.get("date") and booking.get("location"):
            err = validate_booking(booking["location"], ent["date"], booking.get("time"),
                                   booking.get("slot_type", "REPAIR"), self.today.isoformat())
            info = {"action": "followup.booking_date", "resolved": {"location": booking["location"], "date": ent["date"]}}
            if err:
                keep = f" Your booking {booking['ref']} on {booking['date']} stays as it is." if booking.get("ref") else ""
                return f"{err}{keep}", info
            return (f"{booking['location']} has slots on {ent['date']}. Do you want me to move the booking there?"), info
        context = booking.get("location") or s.last_code or ""
        query = f"{text} {context}".strip()
        reply, info = self.kb_answer(query)
        info.update(action="followup.kb", resolved_query=query)
        return reply, info

    # ---- knowledge base --------------------------------------------------------------
    def do_kb(self, text, ent):
        return self.kb_answer(text)

    def kb_answer(self, query: str):
        self.state.last_query = query
        hits = search_kb(query, k=3, config=self.strategy, user=self.user, session=self.session, turn=self.state.turn)
        blocks = [f"[{h['chunk_id']}] ({h['title']}, {h['version']}, section: {h['section']})\n{h['text']}" for h in hits]
        knowledge = "<knowledge>\n" + "\n\n".join(blocks) + "\n</knowledge>"
        retrieved = sum(tokens.count(h["text"]) for h in hits)
        msgs, pinfo = self.build_prompt(f"{knowledge}\n\nQuestion: {query}")
        reply = chat(msgs, decoding=TASK, call_type="chat", ctx=self.ctx(), retrieved_tokens=retrieved)
        return reply, {"action": "kb_answer", "retrieved": [h["chunk_id"] for h in hits],
                       "retrieved_tokens": retrieved, **pinfo}

    # ---- recall from short-term memory -------------------------------------------------
    def do_recall(self, text, ent):
        msgs, pinfo = self.build_prompt(
            text, extra_system="Answer only from the conversation so far. If the user never said it, "
                               "or asked you to forget it, say you don't know. Never guess. "
                               "No knowledge chunks are given for this turn, so add no citation.")
        reply = chat(msgs, decoding=TASK, call_type="chat", ctx=self.ctx())
        return reply, {"action": "recall", **pinfo}

    # ---- forget (short-term part; long-term stores are added in Task 3) -----------------
    def do_forget(self, text, ent):
        target = re.sub(r"^.*?\b(forget|delete|erase|remove)\b\s*", "", text, flags=re.I).strip(" .?!")
        keywords = [w for w in re.findall(r"[a-z]+", target.lower()) if w not in {"my", "the", "that", "please", "number"}]
        values, redacted = set(), []
        for h in self.history:
            if keywords and all(k in h["user"].lower() for k in keywords):
                values.update(re.findall(r"\d[\d ]{5,}\d", h["user"]))
                h["user"] = "[removed at the user's request]"
                h["bot"] = "[removed]"
                redacted.append(h["turn"])
        for v in values:
            self.summary = self.summary.replace(v, "[removed]")
        return (f"Done. I've removed your {target.replace('my ', '')} from this conversation and won't use it again.",
                {"action": "forget", "redacted_turns": redacted, "redacted_values": len(values)})

    def do_ticket_status(self, text, ent):
        t = get_ticket(ent["ticket_id"], user=self.user, ctx=self.ctx())
        if not t:
            return f"I couldn't find {ent['ticket_id']} under your account.", {"action": "ticket_status", "get_ticket": None}
        return (f"{t['ticket_id']} ({t['priority']}, {t['category']}): {t['summary']}. Status: {t['status']}."), \
            {"action": "ticket_status", "get_ticket": t}

    def do_out_of_scope(self, text, ent):
        return ("That one isn't IT. Facilities handles coffee machines, badges, toner and the building, "
                "through the facilities portal."), {"action": "out_of_scope"}

    def do_open(self, text, ent):
        msgs, pinfo = self.build_prompt(text, extra_system="This turn is not a knowledge question: the user is "
                                                           "chatting, thanking you, complaining or telling you something "
                                                           "about themselves. Acknowledge it briefly and naturally (1-2 "
                                                           "sentences). Do not use the fallback sentence, do not invent "
                                                           "policy details or records, and add no citation.")
        reply = chat(msgs, decoding=OPEN, call_type="chat", ctx=self.ctx(), max_tokens=120)
        return reply, {"action": "open", **pinfo}

    # ---- rolling summary ---------------------------------------------------------------
    def fold_summary(self):
        """Fold every exchange that has left the last-2 window into the running summary."""
        for h in self.history[:-2]:
            if h["turn"] <= self.summarised_upto:
                continue
            prompt = SUMMARY_PROMPT.format(summary=self.summary or "(empty)", turn=h["turn"], user=h["user"], bot=h["bot"])
            self.summary = chat([{"role": "user", "content": prompt}], decoding=TASK, call_type="summary",
                                ctx=self.ctx(), max_tokens=200)
            self.summarised_upto = h["turn"]
