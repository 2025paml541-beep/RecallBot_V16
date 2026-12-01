"""Dialogue manager: NLU -> state tracker -> policy (tools / retrieval / memory) -> NLG.

Configurations (the state tracker is on in all of them):
    Task 2 short-term memory strategies, all with the KB:
        full     every previous exchange goes into the prompt
        trim     only the last k = WINDOW_K exchanges
        summary  a rolling summary (second LLM call, call_type="summary") plus the last 2 exchanges
    Task 3/4 configurations add one memory type at a time, all with `trim` as short-term memory:
        no_rag      short-term memory only
        hybrid      + knowledge base (dense + BM25 -> RRF)
        hybrid_sem  + semantic memory (extracted user facts)
        hybrid_mem  + episodic memory (memory stream with importance and reflections)

NLG: templates for everything the task flow must get exactly right (slot questions, clarification,
confirmation summary, booking result, tool results, forget); the LLM for KB answers, recall and open turns.
"""
import datetime as dt
import re

import nlu
import tokens
from config import CONTEXT_WINDOW, SKILLS_DIR, WINDOW_K
from db import book_slot, get_ticket, location_hours, validate_booking
from embedder import embed
from llm import MAX_REPLY, OPEN, TASK, chat
from memory import LongTermMemory, turn_time
from retriever import search_kb
from state import DialogueState

TASK2_CONFIGS = ("full", "trim", "summary")
TASK4_CONFIGS = ("no_rag", "hybrid", "hybrid_sem", "hybrid_mem")
SEM_K, EPI_K = 5, 3          # semantic records and episodes placed in the prompt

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
    def __init__(self, config: str, *, user: str, session: str, today: str, run_id: str,
                 session_first_turn: int = 1, ltm: LongTermMemory | None = None):
        assert config in TASK2_CONFIGS + TASK4_CONFIGS
        self.config = config
        self.strategy = config if config in TASK2_CONFIGS else "trim"
        self.use_kb = config != "no_rag"
        self.ltm = ltm                       # None for full/trim/summary/no_rag/hybrid
        self.user, self.session, self.run_id = user, session, run_id
        self.today = dt.date.fromisoformat(today)
        self.session_first_turn = session_first_turn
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

    def build_prompt(self, user_content: str, extra_system: str = "", use_history: bool = True,
                     knowledge: str = "", memory_query: str | None = None):
        """Assemble the prompt and enforce the token budget: CONTEXT_WINDOW - MAX_REPLY.
        Order: system (procedural memory + instructions), dialogue state, long-term memory, history,
        then the user message (retrieved knowledge + current question).
        Oldest history exchanges are cut first, then the lowest-scored memories; cuts are reported."""
        instructions = self.system_prompt + f"\n\nToday is {self.today.isoformat()}. User id: {self.user}." + \
            (f"\n\n{extra_system}" if extra_system else "")
        state = f"Dialogue state: {self.state_line()}"
        sem, epi = self.recall_memories(memory_query) if memory_query and self.ltm else ([], [])
        exchanges = self.window() if use_history else []
        current = f"Question: {user_content}" if knowledge else user_content
        tail = [{"role": "user", "content": (knowledge + "\n\n" if knowledge else "") + current}]
        summary = self.summary if self.strategy == "summary" and self.summary and use_history else ""

        def head():
            h = [{"role": "system", "content": instructions + "\n" + state}]
            if summary:
                h.append({"role": "system", "content": "Conversation summary so far:\n" + summary})
            if mem := self.memory_block(sem, epi):
                h.append({"role": "system", "content": mem})
            return h

        cut, cut_mem = [], []
        budget = CONTEXT_WINDOW - MAX_REPLY
        while n_tokens(head() + self.history_messages(exchanges) + tail) > budget and (exchanges or epi or sem):
            if exchanges:
                cut.append(exchanges.pop(0)["turn"])
            else:
                cut_mem.append((epi or sem).pop()["id"])
        msgs = head() + self.history_messages(exchanges) + tail
        mem_text = self.memory_block(sem, epi)
        components = {   # measured with the tokenizer, for the context-assembly table (Task 3e)
            "system_and_instructions": tokens.count(instructions),
            "tools": 0,  # tools are called by the dialogue manager, no tool schemas are sent to the model
            "long_term_memory": tokens.count(mem_text),
            "conversation_history": tokens.count(summary) + sum(tokens.count(m["content"]) for m in self.history_messages(exchanges)),
            "retrieved_knowledge": tokens.count(knowledge),
            "current_task": tokens.count(state) + tokens.count(current),
            "message_overhead": 4 * len(msgs),
        }
        return msgs, {"history_turns": [h["turn"] for h in exchanges], "cut_turns": cut, "cut_memories": cut_mem,
                      "prompt_tokens_est": n_tokens(msgs), "components": components,
                      "semantic_used": [{"id": r["id"], "key": r["key"], "value": r["value"], "cosine": r["cosine"]} for r in sem],
                      "episodes_used": [{k: r[k] for k in ("id", "kind", "importance", "recency", "relevance", "score")} for r in epi],
                      "memory_tokens": tokens.count(mem_text)}

    # ---- long-term memory in the prompt ------------------------------------------------
    def now(self) -> dt.datetime:
        return turn_time(self.today.isoformat(), self.session_first_turn, self.state.turn)

    def recall_memories(self, query: str):
        qvec = embed([query], **self.ctx())[0]
        sem = self.ltm.search_semantic(qvec, SEM_K) if self.ltm.use_sem else []
        epi = self.ltm.search_episodes(qvec, self.now(), EPI_K, query=query, session=self.session) \
            if self.ltm.use_epi else []
        return sem, epi

    def memory_block(self, sem, epi) -> str:
        parts = []
        if sem:
            parts.append("<user_memory>\n" + "\n".join(
                f"[{r['id']}] {r['key']}: {r['value']} (stated {r['date']})" for r in sem) + "\n</user_memory>")
        if epi:
            def ago(r):
                days = (self.now().date() - dt.date.fromisoformat(r["ts"][:10])).days
                return "today" if days == 0 else f"{days} days ago"
            parts.append("<episodes>\n" + "\n".join(
                f"[{r['id']}] {r['ts'][:10]} ({ago(r)}): {r['text']}" for r in epi) + "\n</episodes>")
        return "\n".join(parts)

    def state_line(self) -> str:
        s = self.state
        parts = [f"task={s.active_task}", f"slots={s.slots}", f"awaiting_confirmation={s.awaiting_confirmation}"]
        if s.last_booking:
            parts.append(f"last_booking={s.last_booking}")
        if s.last_code:
            parts.append(f"last_code={s.last_code}")
        return "; ".join(parts)

    def ctx(self) -> dict:
        return {"config": self.config, "user": self.user, "session": self.session, "turn": self.state.turn}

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
        if self.ltm and not self.ltm.read_only:
            trace["memory_write"] = self.write_memory(turn, text, intent, info)
        return trace

    # ---- long-term memory writes (after the reply) ------------------------------------
    def write_memory(self, turn, text, intent, info) -> dict:
        out = {}
        if self.ltm.use_sem and intent != "forget":
            facts = self.ltm.extract_facts(text, self.ctx())
            out["extracted"] = facts
            out["semantic"] = [self.ltm.add_fact(f["key"], f["value"], session=self.session, turn=turn,
                                                 date=self.today.isoformat(), ctx=self.ctx()) for f in facts]
        if self.ltm.use_epi:
            ep = self.ltm.add_episode(self.episode_text(text, info), kind="event", session=self.session,
                                      turn=turn, ts=self.now(), ctx=self.ctx())
            out["episode"] = {"id": ep["id"], "importance": ep["importance"], "text": ep["text"]}
        self.ltm.save()
        return out

    def episode_text(self, text, info) -> str:
        """What happened this turn, in one line (the bot's free-text reply is not stored, only tool results)."""
        line = f"User said: \"{text}\""
        act = info.get("action", "")
        if act == "book_slot.write":
            b = self.state.last_booking
            t = get_ticket(b["ticket_id"], user=self.user, ctx=self.ctx()) if b.get("ticket_id") else None
            line += (f" Bot booked {b['ref']}: {b['slot_type']} at {b['location']} on {b['date']} at {b['time']}"
                     + (f" for ticket {t['ticket_id']} ({t['summary']})" if t else "") + ".")
        elif act == "ticket_status" and info.get("get_ticket"):
            t = info["get_ticket"]
            line += f" Bot looked up {t['ticket_id']}: status {t['status']}."
        elif act == "forget":
            line += " Bot deleted the requested data from all memories."
        return line

    def end_session(self) -> list[dict]:
        """Reflection at the end of a session, written back into the episodic stream."""
        if not (self.ltm and self.ltm.use_epi):
            return []
        rf = self.ltm.reflect(session=self.session, date=self.today.isoformat(),
                              ts=self.now() + dt.timedelta(minutes=1), ctx=self.ctx())
        self.ltm.save()
        return rf

    # ---- task: book_slot -------------------------------------------------------------
    def do_booking(self, text, ent):
        s = self.state
        info = {"action": "book_slot.step"}
        if not s.slots.get("location"):
            # Slot filling from memory: semantic record `site` when semantic memory is on,
            # otherwise only what the short-term memory still shows (strategy-dependent).
            site = self.ltm.current_fact("site") if self.ltm and self.ltm.use_sem else None
            if site and (loc := nlu.find_location(site["value"])):
                s.slots["location"] = loc
                info["location_from"] = f"semantic {site['id']}"
            else:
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
        if not self.use_kb:   # no_rag: short-term memory only, the model answers without retrieval
            msgs, pinfo = self.build_prompt(query)
            reply = chat(msgs, decoding=TASK, call_type="chat", ctx=self.ctx())
            return reply, {"action": "kb_answer.no_rag", "retrieved": [], "retrieved_tokens": 0, **pinfo}
        hits = search_kb(query, k=3, config=self.config, user=self.user, session=self.session, turn=self.state.turn)
        blocks = [f"[{h['chunk_id']}] ({h['title']}, {h['version']}, section: {h['section']})\n{h['text']}" for h in hits]
        knowledge = "<knowledge>\n" + "\n\n".join(blocks) + "\n</knowledge>"
        msgs, pinfo = self.build_prompt(query, knowledge=knowledge, memory_query=query)
        retrieved = sum(tokens.count(h["text"]) for h in hits) + pinfo["memory_tokens"]
        reply = chat(msgs, decoding=TASK, call_type="chat", ctx=self.ctx(), retrieved_tokens=retrieved)
        return reply, {"action": "kb_answer", "retrieved": [h["chunk_id"] for h in hits],
                       "retrieved_tokens": retrieved, **pinfo}

    # ---- recall from short-term memory -------------------------------------------------
    def do_recall(self, text, ent):
        source = "the conversation so far" + (", <user_memory> and <episodes>" if self.ltm else "")
        cite = (" Cite the ID of every memory you use, e.g. [SEM-A02-1] or [EP-A19]." if self.ltm
                else " No knowledge chunks are given for this turn, so add no citation.")
        msgs, pinfo = self.build_prompt(
            text, memory_query=text,
            extra_system=f"Answer only from {source}. If the user never said it, or asked you to forget it, "
                         f"say you don't know. Never guess.{cite}")
        reply = chat(msgs, decoding=TASK, call_type="chat", ctx=self.ctx(), retrieved_tokens=pinfo["memory_tokens"])
        return reply, {"action": "recall", "retrieved_tokens": pinfo["memory_tokens"], **pinfo}

    # ---- forget: short-term history, summary and (Task 3) the long-term stores ----------------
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
        info = {"action": "forget", "redacted_turns": redacted, "redacted_values": len(values)}
        if self.ltm:
            info["long_term"] = self.ltm.forget(keywords, values)
            self.ltm.save()
        where = "this conversation and my memory" if self.ltm else "this conversation"
        return (f"Done. I've removed your {target.replace('my ', '')} from {where} and won't use it again.", info)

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
        msgs, pinfo = self.build_prompt(text, memory_query=text, extra_system="This turn is not a knowledge question: the user is "
                                                           "chatting, thanking you, complaining or telling you something "
                                                           "about themselves. Acknowledge it briefly and naturally (1-2 "
                                                           "sentences). Do not use the fallback sentence, do not invent "
                                                           "policy details or records, and add no citation.")
        reply = chat(msgs, decoding=OPEN, call_type="chat", ctx=self.ctx(), max_tokens=120,
                     retrieved_tokens=pinfo["memory_tokens"])
        return reply, {"action": "open", "retrieved_tokens": pinfo["memory_tokens"], **pinfo}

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
