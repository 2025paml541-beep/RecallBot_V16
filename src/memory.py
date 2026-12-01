"""Long-term memory (Task 3c, 3d): semantic records and the episodic stream, both on disk.

Everything lives in memory/<run_id>_<config>/ and is rewritten after every change, so Session B
(a new process) knows only what is on disk:
    semantic.json      keyed user facts  {id, user, key, value, source_turn, session, date, status}
    semantic_vecs.npy  one embedding per record (same order), the semantic vector index
    episodes.json      the memory stream {id, user, kind, text, session, turn, ts, importance, sources}
    episodes_vecs.npy  one embedding per episode / reflection (same order)

Semantic memory (like the CS5 fact notebook)
    extract_facts()  LLM call (call_type=extract) turns one user turn into {key, value} records;
                     filler turns return nothing.
    add_fact()       an existing current record with the same key is marked "superseded", so a stale
                     fact can never be retrieved again (same fix as the CS4 stale-chunk failure).
    forget()         deletes matching records from the store AND the vector index.

Episodic memory (like the Generative Agents memory stream in CS5)
    add_episode()    time-stamped entry + importance 1-10 rated by the LLM (call_type=importance).
    score()          w_rec * recency + w_imp * importance + w_rel * relevance, each min-max normalised
                     over the candidates; recency = DECAY ** hours since the episode.
    reflect()        end of a session: LLM call (call_type=reflect) writes insights back into the stream.
    forget()         deletes episodes and reflections that mention the forgotten fact.

Task 4(b) fix, opt-in (`labels=True`, `run_session.py --episode-labels`, first used in r18; tested offline in r14
by src/fix_episode_labels.py). At write time the LLM names each episode's type (call_type=label) and the
embedded text starts with it ("Complaint: User said ..."). At read time, episodes labelled `question` are not
candidates (they only echo the query), and when the query refers to the past ("before", "last time", ...),
episodes of the current session are not candidates either. Runs before r18 used neither.
"""
import datetime as dt
import json
import re
import shutil

import numpy as np

from config import MEMORY_DIR
from embedder import embed
from llm import TASK, chat

DECAY = 0.995                      # recency decay per hour (Generative Agents)
WEIGHTINGS = {                     # (recency, importance, relevance), compared in src/eval_episodic.py
    "equal": (1.0, 1.0, 1.0),
    "relevance_heavy": (0.5, 0.5, 2.0),
}
SESSION_START_HOUR = 10            # scripted sessions: turn n of a session happens at 10:00 + 2 min per turn
MIN_PER_TURN = 2

EXTRACT_PROMPT = """You maintain the profile of an employee for the IT service desk.
Extract the facts the USER states about themselves in the message below: identity, team, office/site,
phones and contact preference, devices and asset tags, work pattern, time preferences, upcoming plans.

Rules
- Only facts about the user that stay true after this conversation. Not questions, not requests,
  not problems they are reporting, not bookings, complaints or decisions (those are events), not small talk.
- Use these keys when they fit: name, employee_id, team, site, company_phone, personal_mobile,
  contact_preference, asset_tag, laptop_model, wfh_days, time_preference, upcoming_travel.
  Otherwise use a short snake_case key.
- One record per key. Copy codes and IDs exactly, character by character (e.g. AST-CHN-004512, HW-STD-14).
- Values are short. If the user says they have none of something, the value is "none".
- If the message states no such fact, return {{"facts": []}}.

Return JSON only: {{"facts": [{{"key": "...", "value": "..."}}]}}

Message: {text}"""

IMPORTANCE_PROMPT = """On the scale of 1 to 10, where 1 is purely mundane (for example a greeting, thanks or
small talk) and 10 is extremely important for future IT support of this user (for example a confirmed booking,
a complaint about the service, a security incident), rate the likely importance of the following memory
of an IT helpdesk assistant.
Memory: {text}
Answer with one integer only."""

REFLECT_PROMPT = """Below are memories from an IT helpdesk conversation with one employee on {date}.
{memories}

What are the 2 most important high-level insights about this employee's IT situation that the service desk
should keep in mind next time? Write one insight per line, each ending with the memory IDs it is based on in
brackets, for example: The user's laptop is under repair. [EP-A19]
Do not include phone numbers or anything the user asked to forget."""


EPISODE_TYPES = ["complaint", "booking", "decision", "fact", "question", "request", "forget", "smalltalk"]
LABEL_PROMPT = """Classify this memory from an IT helpdesk conversation into exactly one type:
complaint (the user is unhappy about the service), booking (an appointment was made or changed), decision (the user
decided to do something), fact (the user told us something about themselves), question (the user asked a question),
request (the user asked the bot to do something), forget (data was deleted), smalltalk (greeting, thanks).
Memory: {text}
Answer with the type only."""
PAST_CUE = re.compile(r"\b(before|last time|previous(ly)?|earlier)\b", re.I)


def turn_time(date: str, session_first_turn: int, turn: int) -> dt.datetime:
    d = dt.datetime.fromisoformat(date).replace(hour=SESSION_START_HOUR)
    return d + dt.timedelta(minutes=MIN_PER_TURN * (turn - session_first_turn))


class VecStore:
    """A list of JSON records plus an aligned float32 matrix, saved as <name>.json + <name>_vecs.npy."""

    def __init__(self, folder, name):
        self.json_path, self.vec_path = folder / f"{name}.json", folder / f"{name}_vecs.npy"
        self.records = json.loads(self.json_path.read_text()) if self.json_path.exists() else []
        self.vecs = np.load(self.vec_path) if self.vec_path.exists() else np.zeros((0, 384), np.float32)
        assert len(self.records) == len(self.vecs), f"{self.json_path} and its vectors are out of sync"

    def add(self, rec, vec):
        self.records.append(rec)
        self.vecs = np.vstack([self.vecs, vec[None, :]])

    def delete(self, ids: set):
        keep = [i for i, r in enumerate(self.records) if r["id"] not in ids]
        self.records = [self.records[i] for i in keep]
        self.vecs = self.vecs[keep] if keep else np.zeros((0, self.vecs.shape[1]), np.float32)

    def save(self):
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        self.json_path.write_text(json.dumps(self.records, indent=1, ensure_ascii=False))
        np.save(self.vec_path, self.vecs)


class LongTermMemory:
    def __init__(self, run_id: str, config: str, *, user: str, semantic: bool, episodic: bool,
                 fresh: bool = False, weighting: str = "relevance_heavy", labels: bool = False):
        self.folder = MEMORY_DIR / f"{run_id}_{config}"
        if fresh and self.folder.exists():
            shutil.rmtree(self.folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.user, self.use_sem, self.use_epi = user, semantic, episodic
        self.weights = WEIGHTINGS[weighting]
        self.weighting = weighting
        self.sem = VecStore(self.folder, "semantic")
        self.epi = VecStore(self.folder, "episodes")
        self.read_only = False     # probe copies never write to disk
        # 4(b) fix: on when asked, or when the stream on disk was written with labels (Session B of such a run)
        self.labels = labels or any("label" in r for r in self.epi.records)

    def save(self):
        if not self.read_only:
            self.sem.save()
            self.epi.save()

    # ---- semantic memory ------------------------------------------------------------
    def extract_facts(self, text: str, ctx: dict) -> list[dict]:
        raw = chat([{"role": "user", "content": EXTRACT_PROMPT.format(text=text)}], decoding=TASK,
                   call_type="extract", ctx=ctx, max_tokens=200)
        # The MLX model has no structured-output mode, so take the first {...} block from the text reply.
        m = re.search(r"\{.*\}", raw, re.S)
        try:
            facts = json.loads(m.group(0)).get("facts", []) if m else []
        except (json.JSONDecodeError, AttributeError):
            facts = []
        out = []
        for f in facts:
            if isinstance(f, dict) and str(f.get("key", "")).strip() and str(f.get("value", "")).strip():
                out.append({"key": re.sub(r"\W+", "_", str(f["key"]).strip().lower()).strip("_"),
                            "value": str(f["value"]).strip()})
        return out

    def add_fact(self, key, value, *, session, turn, date, ctx) -> dict:
        superseded = []
        for r in self.sem.records:
            if r["user"] == self.user and r["key"] == key and r["status"] == "current":
                r["status"] = "superseded"
                r["superseded_by_turn"] = turn
                superseded.append(r["id"])
        n = sum(1 for r in self.sem.records if r["session"] == session and r["source_turn"] == turn) + 1
        rec = {"id": f"SEM-{session}{turn:02d}-{n}", "user": self.user, "key": key, "value": value,
               "source_turn": turn, "session": session, "date": date, "status": "current"}
        vec = embed([f"{key.replace('_', ' ')}: {value}"], **ctx)[0]
        self.sem.add(rec, vec)
        return {"added": rec["id"], "superseded": superseded}

    def current_fact(self, key: str) -> dict | None:
        cur = [r for r in self.sem.records if r["user"] == self.user and r["key"] == key and r["status"] == "current"]
        return cur[-1] if cur else None

    def search_semantic(self, qvec, k=5) -> list[dict]:
        idx = [i for i, r in enumerate(self.sem.records) if r["user"] == self.user and r["status"] == "current"]
        if not idx:
            return []
        sims = self.sem.vecs[idx] @ qvec
        order = np.argsort(-sims)[:k]
        return [dict(self.sem.records[idx[j]], cosine=round(float(sims[j]), 4)) for j in order]

    # ---- episodic memory ------------------------------------------------------------
    def rate_importance(self, text: str, ctx: dict) -> int:
        raw = chat([{"role": "user", "content": IMPORTANCE_PROMPT.format(text=text)}], decoding=TASK,
                   call_type="importance", ctx=ctx, max_tokens=5)
        m = re.search(r"\d+", raw)
        return max(1, min(10, int(m.group(0)))) if m else 1

    def label_episode(self, text: str, ctx: dict) -> str:
        raw = chat([{"role": "user", "content": LABEL_PROMPT.format(text=text)}], decoding=TASK,
                   call_type="label", ctx=ctx, max_tokens=5).lower()
        return next((t for t in EPISODE_TYPES if t in raw), "fact")

    def add_episode(self, text: str, *, kind: str, session: str, turn: int, ts: dt.datetime, ctx: dict,
                    sources=None, ep_id=None) -> dict:
        imp = self.rate_importance(text, ctx)
        rec = {"id": ep_id or f"EP-{session}{turn:02d}", "user": self.user, "kind": kind, "text": text,
               "session": session, "turn": turn, "ts": ts.isoformat(), "importance": imp, "sources": sources or []}
        embedded = text
        if self.labels:
            rec["label"] = "reflection" if kind == "reflection" else self.label_episode(text, ctx)
            embedded = f"{rec['label'].capitalize()}: {text}"
        self.epi.add(rec, embed([embedded], **ctx)[0])
        return rec

    def score(self, qvec, now: dt.datetime, weighting: str | None = None) -> list[dict]:
        """All episodes of this user with their three components and the combined score, best first."""
        w_rec, w_imp, w_rel = WEIGHTINGS[weighting] if weighting else self.weights
        idx = [i for i, r in enumerate(self.epi.records) if r["user"] == self.user]
        if not idx:
            return []
        recs = [self.epi.records[i] for i in idx]
        hours = np.array([max(0.0, (now - dt.datetime.fromisoformat(r["ts"])).total_seconds() / 3600) for r in recs])
        recency = DECAY ** hours
        importance = np.array([r["importance"] for r in recs], float)
        relevance = self.epi.vecs[idx] @ qvec

        def norm(x):
            return (x - x.min()) / (x.max() - x.min()) if x.max() > x.min() else np.ones_like(x)

        total = w_rec * norm(recency) + w_imp * norm(importance) + w_rel * norm(relevance)
        rows = [dict(r, recency=round(float(a), 4), relevance=round(float(c), 4), score=round(float(s), 4))
                for r, a, c, s in zip(recs, recency, relevance, total)]
        return sorted(rows, key=lambda r: (-r["score"], r["id"]))

    def search_episodes(self, qvec, now, k=3, query: str = "", session: str | None = None) -> list[dict]:
        ranked = self.score(qvec, now)
        if self.labels:
            past = bool(PAST_CUE.search(query))
            ranked = [r for r in ranked if r.get("label") != "question"
                      and not (past and session and r["session"] == session)]
        return ranked[:k]

    def reflect(self, *, session: str, date: str, ts: dt.datetime, ctx: dict, top_n=10) -> list[dict]:
        eps = [r for r in self.epi.records if r["user"] == self.user and r["session"] == session and r["kind"] == "event"]
        eps = sorted(eps, key=lambda r: (-r["importance"], r["turn"]))[:top_n]
        if not eps:
            return []
        memories = "\n".join(f"[{r['id']}] (importance {r['importance']}) {r['text']}" for r in sorted(eps, key=lambda r: r["turn"]))
        raw = chat([{"role": "user", "content": REFLECT_PROMPT.format(date=date, memories=memories)}],
                   decoding=TASK, call_type="reflect", ctx=ctx, max_tokens=200)
        out = []
        for line in [ln.strip(" -*0123456789.") for ln in raw.splitlines() if ln.strip()][:2]:
            sources = re.findall(r"EP-[AB]\d{2}", line)
            rid = f"RF-{session}{len(out) + 1}"
            out.append(self.add_episode(f"Reflection after session {session} ({date}): {line}", kind="reflection",
                                        session=session, turn=ctx["turn"], ts=ts, ctx=ctx, sources=sources, ep_id=rid))
        return out

    # ---- forget (semantic + episodic) ----------------------------------------------------
    def forget(self, keywords: list[str], values: set[str]) -> dict:
        """Delete semantic records whose key/value contains all keywords, then every episode or reflection
        that mentions any of their values (digits compared without spaces) or all the keywords."""
        def text_of(r):
            return f"{r['key'].replace('_', ' ')} {r['value']}".lower()
        sem_ids = {r["id"] for r in self.sem.records
                   if r["user"] == self.user and keywords and all(k in text_of(r) for k in keywords)}
        values = set(values) | {r["value"] for r in self.sem.records if r["id"] in sem_ids}
        self.sem.delete(sem_ids)

        def digits(s):
            return re.sub(r"\D", "", s)
        dvals = {digits(v) for v in values if len(digits(v)) >= 6}

        def mentions(r):
            low = r["text"].lower()
            return any(d in digits(r["text"]) for d in dvals) or (keywords and all(k in low for k in keywords))
        epi_ids = {r["id"] for r in self.epi.records if r["user"] == self.user and mentions(r)}
        self.epi.delete(epi_ids)
        return {"semantic_deleted": sorted(sem_ids), "episodes_deleted": sorted(epi_ids)}
