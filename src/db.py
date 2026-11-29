"""SQLite back-end and the two database tools: get_ticket (read) and book_slot (write).

book_slot is only ever called by the dialogue manager after the user has said yes to the
confirmation summary (state.awaiting_confirmation). Every tool call is logged with 0 tokens.
"""
import datetime as dt
import json
import sqlite3
import time

from call_logger import log_call
from config import DB_DIR

DB_PATH = DB_DIR / "recallbot.sqlite"
SEED = DB_DIR / "seed.json"


def connect() -> sqlite3.Connection:
    new = not DB_PATH.exists()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    if new:
        _init(con)
    return con


def _init(con):
    seed = json.loads(SEED.read_text())
    con.executescript("""
        CREATE TABLE tickets (ticket_id TEXT PRIMARY KEY, user TEXT, type TEXT, category TEXT,
                              priority TEXT, summary TEXT, status TEXT, opened TEXT, closed TEXT);
        CREATE TABLE locations (code TEXT PRIMARY KEY, weekday_open TEXT, weekday_close TEXT,
                                saturday INTEGER, sat_open TEXT, sat_close TEXT);
        CREATE TABLE bookings (ref TEXT PRIMARY KEY, run_id TEXT, config TEXT, user TEXT,
                               location TEXT, date TEXT, time TEXT, slot_type TEXT, ticket_id TEXT,
                               created_ts TEXT);
    """)
    for t in seed["tickets"]:
        con.execute("INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?,?)",
                    (t["ticket_id"], t["user"], t["type"], t["category"], t["priority"],
                     t["summary"], t["status"], t["opened"], t["closed"]))
    for code, s in seed["slots"].items():
        sat = s.get("saturday_hours", [None, None])
        con.execute("INSERT INTO locations VALUES (?,?,?,?,?,?)",
                    (code, s["weekday_hours"][0], s["weekday_hours"][1], int(s["saturday"]), sat[0], sat[1]))
    con.commit()


def location_hours(code: str) -> dict | None:
    with connect() as con:
        r = con.execute("SELECT * FROM locations WHERE code=?", (code,)).fetchone()
    return dict(r) if r else None


def validate_booking(location, date, time_, slot_type, today: str) -> str | None:
    """Return an error message if the booking breaks a KB-SVC-002 rule, else None."""
    hours = location_hours(location)
    if not hours:
        return f"{location} is not a tech-bar location (BLR-TB1, CHN-TB2 or HYD-TB3)."
    d = dt.date.fromisoformat(date)
    t0 = dt.date.fromisoformat(today)
    if d < t0 or (d - t0).days > 14:
        return "Slots can be booked from today up to 14 days ahead."
    if d.weekday() == 6:
        return "The tech bars are closed on Sunday."
    if d.weekday() == 5:
        if not hours["saturday"]:
            return f"{location} has no Saturday slots; Saturday slots exist only at BLR-TB1 (QUICK and REPAIR)."
        if slot_type not in ("QUICK", "REPAIR"):
            return "Saturday slots are only for QUICK and REPAIR."
        open_, close = hours["sat_open"], hours["sat_close"]
    else:
        open_, close = hours["weekday_open"], hours["weekday_close"]
    if time_ and not (open_ <= time_ < close):
        return f"{location} is open {open_}-{close} on that day."
    return None


def get_ticket(ticket_id: str, *, user: str, ctx: dict) -> dict | None:
    start = time.time()
    with connect() as con:
        r = con.execute("SELECT * FROM tickets WHERE ticket_id=? AND user=?", (ticket_id, user)).fetchone()
    log_call(ctx["config"], user, ctx["session"], ctx["turn"], "tool", "get_ticket", 0, 0, 0, start)
    return dict(r) if r else None


def book_slot(location, date, time_, slot_type, ticket_id, *, user: str, ctx: dict, run_id: str) -> str:
    """Database WRITE. Caller must have the user's explicit confirmation."""
    start = time.time()
    with connect() as con:
        n = con.execute("SELECT COUNT(*) FROM bookings WHERE ref LIKE ?", (f"TB-{date.replace('-', '')}-%",)).fetchone()[0]
        ref = f"TB-{date.replace('-', '')}-{n + 1:03d}"
        con.execute("INSERT INTO bookings VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (ref, run_id, ctx["config"], user, location, date, time_, slot_type, ticket_id,
                     dt.datetime.now().astimezone().isoformat(timespec="seconds")))
    log_call(ctx["config"], user, ctx["session"], ctx["turn"], "tool", "book_slot", 0, 0, 0, start)
    return ref
