"""Dialogue state tracker. Kept on in every configuration (full, trim, summary).

Fields
    turn                    current user turn number
    intent                  last NLU intent
    active_task             "book_slot" while a booking is being filled, else None
    slots                   location, date, time, slot_type, ticket_id for book_slot
    awaiting_confirmation   True after the summary is shown; book_slot runs only on a yes
    pending_clarification   slot name the bot asked to clarify (e.g. "time"), else None
    last_query              last knowledge-base query (resolved), for follow-ups
    last_code               last code/ID mentioned (e.g. VPN-ERR-812)
    last_code_family        its prefix (e.g. VPN-ERR), so "And 2038?" -> VPN-ERR-2038
    last_booking            reference and slots of the last confirmed booking
"""
from dataclasses import asdict, dataclass, field

SLOT_ORDER = ("slot_type", "location", "date", "time")   # ticket_id optional


@dataclass
class DialogueState:
    turn: int = 0
    intent: str | None = None
    active_task: str | None = None
    slots: dict = field(default_factory=dict)
    awaiting_confirmation: bool = False
    pending_clarification: str | None = None
    last_query: str | None = None
    last_code: str | None = None
    last_code_family: str | None = None
    last_booking: dict | None = None

    def update(self, turn: int, nlu: dict):
        self.turn = turn
        self.intent = nlu["intent"]
        ent = nlu["entities"]
        codes = ent.get("codes") or []
        if codes:
            self.last_code = codes[-1]
            if "-" in self.last_code:
                self.last_code_family = self.last_code.rsplit("-", 1)[0]
        if self.intent == "book_slot":
            self.active_task = "book_slot"
            self.awaiting_confirmation = False
        if self.active_task == "book_slot" and self.intent in ("book_slot", "provide_slot", "confirm_no"):
            for k in ("location", "date", "time", "slot_type", "ticket_id"):
                if k in ent:
                    self.slots[k] = ent[k]
                    if self.pending_clarification == k:
                        self.pending_clarification = None

    def missing_slots(self) -> list[str]:
        return [s for s in SLOT_ORDER if not self.slots.get(s)]

    def finish_booking(self, ref: str):
        self.last_booking = {"ref": ref, **self.slots}
        self.active_task = None
        self.slots = {}
        self.awaiting_confirmation = False
        self.pending_clarification = None

    def snapshot(self) -> dict:
        return asdict(self)
