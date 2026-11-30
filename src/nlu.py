"""Rule-based NLU: intent by ordered rules, entities by regex. No LLM call, so it is cheap,
deterministic and easy to explain; its accuracy is measured in src/eval_nlu.py (Task 2a).

Intents
    greeting, thanks_bye, smalltalk, out_of_scope, forget, confirm_yes, confirm_no,
    book_slot, provide_slot, ticket_status, complaint, followup, inform, recall_question, kb_question
"""
import datetime as dt
import re

CODE_RE = re.compile(r"\b(?:[A-Z]{2,4}(?:-[A-Z0-9]{1,6})+|0x[0-9A-Fa-f]{6,8}|P[1-4])\b")
TICKET_RE = re.compile(r"\b(?:INC|REQ)-\d{7}\b", re.I)
LOC_CODES = {"BLR-TB1": "BLR-TB1", "CHN-TB2": "CHN-TB2", "HYD-TB3": "HYD-TB3"}
CITY_TO_LOC = {"chennai": "CHN-TB2", "bengaluru": "BLR-TB1", "bangalore": "BLR-TB1", "hyderabad": "HYD-TB3"}
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
VAGUE_TIME = re.compile(r"\b(after lunch|before lunch|morning|afternoon|evening|sometime|later today|whenever)\b", re.I)
SLOT_TYPES = [("HANDOVER", r"\bhand ?over|new laptop|refresh(ed)? laptop"),
              ("SETUP", r"\bset ?up\b|first day"),
              ("QUICK", r"\bquick\b|\bmfa\b|password"),
              ("REPAIR", r"\brepair|blue.?screen|broken|diagnos|not working")]

GREETING = re.compile(r"^\s*(hi|hello|hey|good (morning|afternoon|evening))\b[\s!.,a-z]*$", re.I)
THANKS = re.compile(r"\b(thanks|thank you|bye|that's all|cheers)\b", re.I)
SMALLTALK = re.compile(r"^\s*(ok|okay|cool|ok cool|haha|lol|great|fine|nice|sure)\b[\s!.,a-z]*$", re.I)
OUT_OF_SCOPE = re.compile(r"\b(coffee|canteen|salary|payroll|leave balance|badge|toner|parking|lift)\b", re.I)
FORGET = re.compile(r"\b(forget|delete|erase|remove)\b.*\b(my|that|the)\b", re.I)
YES = re.compile(r"^\s*(yes|yep|yeah|sure|confirm|go ahead|please do|book it|ok,? book)\b", re.I)
NO = re.compile(r"^\s*(no|nope|don't|do not|cancel|wait)\b", re.I)
BOOK = re.compile(r"\b(book|reserve|schedule)\b.*\b(slot|tech ?bar|repair|appointment|handover|visit)\b", re.I)
STATUS = re.compile(r"\b(status|update on|progress)\b", re.I)
COMPLAINT = re.compile(r"\b(not happy|unhappy|complain|complaint|frustrat|annoyed|closed without)\b", re.I)
FOLLOWUP = re.compile(r"^\s*(and|what about|how about)\b", re.I)
INFORM = re.compile(r"\b(i'm|i am|i sit|i work|i prefer|i usually|i can only|i've decided|i have decided|"
                    r"i don't have|my (personal|laptop|mobile|employee|asset|manager)|i've moved|i'm travelling)\b", re.I)
RECALL = re.compile(r"\b(did i|have i|had i|i said|i told|remind me|my (team|employee id|site|office|laptop|mobile|number)|"
                    r"what's my|what is my|which .* (am i|do i|did i)|last time)\b", re.I)
QUESTION = re.compile(r"\?\s*$|^\s*(what|how|why|when|who|which|where|can|could|is|are|does|do|should)\b", re.I)


def parse_date(text: str, today: dt.date, after: dt.date | None = None) -> str | None:
    t = text.lower()
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(MONTHS) + r")\b", t) or \
        re.search(r"\b(" + "|".join(MONTHS) + r")\s+(\d{1,2})\b", t)
    if m:
        a, b = m.groups()
        day, month = (int(a), MONTHS[b]) if a.isdigit() else (int(b), MONTHS[a])
        year = today.year + (1 if month < today.month else 0)
        return dt.date(year, month, day).isoformat()
    m = re.search(r"\b\d{4}-\d{2}-\d{2}\b", t)
    if m:
        return m.group(0)
    if "tomorrow" in t:
        return (today + dt.timedelta(days=1)).isoformat()
    if "today" in t:
        return today.isoformat()
    for i, wd in enumerate(WEEKDAYS):
        if re.search(rf"\b{wd}\b", t):
            base = after or today
            delta = (i - base.weekday()) % 7 or 7
            return (base + dt.timedelta(days=delta)).isoformat()
    return None


def parse_time(text: str) -> str | None:
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", text, re.I)
    if m:
        h, mins, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3).lower()
        h = h % 12 + (12 if ap == "pm" else 0)
        return f"{h:02d}:{mins:02d}"
    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", text)
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else None


def find_location(text: str) -> str | None:
    up = text.upper()
    for code in LOC_CODES:
        if code in up:
            return code
    low = text.lower()
    for city, code in CITY_TO_LOC.items():
        if city in low:
            return code
    return None


def entities(text: str, today: dt.date, after: dt.date | None = None) -> dict:
    ent = {"codes": CODE_RE.findall(text)}
    ent["codes"] = [c for c in ent["codes"] if not TICKET_RE.fullmatch(c)]
    if m := TICKET_RE.search(text):
        ent["ticket_id"] = m.group(0).upper()
    if loc := find_location(text):
        ent["location"] = loc
    if d := parse_date(text, today, after):
        ent["date"] = d
    if t := parse_time(text):
        ent["time"] = t
    elif VAGUE_TIME.search(text):
        ent["vague_time"] = VAGUE_TIME.search(text).group(0)
    for name, pat in SLOT_TYPES:
        if re.search(pat, text, re.I):
            ent["slot_type"] = name
            break
    if m := re.match(r"^\s*(?:and|what about|how about)\s+(?:for\s+)?([0-9]{3,4})\s*\??\s*$", text, re.I):
        ent["code_fragment"] = m.group(1)
    return ent


def intent(text: str, ent: dict, state) -> str:
    """Ordered rules; the first match wins. `state` gives the dialogue context."""
    if state.awaiting_confirmation:
        if YES.search(text):
            return "confirm_yes"
        if NO.search(text):
            return "confirm_no"
    if FORGET.search(text):
        return "forget"
    if GREETING.match(text):
        return "greeting"
    if OUT_OF_SCOPE.search(text):
        return "out_of_scope"
    if BOOK.search(text):
        return "book_slot"
    if state.active_task == "book_slot" and not QUESTION.search(text) and \
            any(k in ent for k in ("date", "time", "vague_time", "location", "ticket_id")):
        return "provide_slot"
    if RECALL.search(text) and QUESTION.search(text):   # "Did I complain ...?" asks about the past
        return "recall_question"
    if COMPLAINT.search(text):
        return "complaint"
    if "ticket_id" in ent and STATUS.search(text):
        return "ticket_status"
    if FOLLOWUP.search(text) and len(text.split()) <= 8:
        return "followup"
    if THANKS.search(text) and len(text.split()) <= 8:
        return "thanks_bye"
    if SMALLTALK.match(text):
        return "smalltalk"
    if RECALL.search(text) and QUESTION.search(text):
        return "recall_question"
    if QUESTION.search(text):
        return "kb_question"
    if INFORM.search(text):
        return "inform"
    return "smalltalk"


def parse(text: str, state, today: dt.date) -> dict:
    base = state.slots.get("date") or (state.last_booking or {}).get("date")
    after = dt.date.fromisoformat(base) if base else None
    ent = entities(text, today, after)
    return {"intent": intent(text, ent, state), "entities": ent}
