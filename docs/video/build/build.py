"""Build the frames of the RecallBot V16 demo video and a manifest (frame path, seconds) for the encoder.

Terminal scenes replay the real r18 console output (rebuilt from the run's transcripts and probe answers) and the
real output of commands run on the repo; VS Code scenes render the real source files with their real line numbers.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pygments.lexers import PythonLexer
from pygments.token import Token

REPO = Path(sys.argv[1])
V = Path(sys.argv[2])          # scratch video dir: slides/, pdf/, cmd/, console_*.txt
FR = V / "frames"
FR.mkdir(exist_ok=True)
for f in FR.glob("*.png"):
    f.unlink()
W, H = 1920, 1080

MONO = "/System/Library/Fonts/Menlo.ttc"
SANS = "/System/Library/Fonts/SFNS.ttf"
f_term = ImageFont.truetype(MONO, 19)
f_code = ImageFont.truetype(MONO, 21)
f_ui = ImageFont.truetype(SANS, 17)
f_ui_b = ImageFont.truetype(SANS, 18)
f_cap = ImageFont.truetype(SANS, 30)
f_cap_s = ImageFont.truetype(SANS, 22)
f_lbl = ImageFont.truetype(SANS, 20)

manifest, marks = [], []
clock = 0.0
n_frame = 0


HB = 968                       # everything below this line is the subtitle band (drawn later in compose.py)


def emit(img, dur, hold=True):
    global clock, n_frame
    p = FR / f"f{n_frame:05d}.png"
    img.save(p, compress_level=1)
    manifest.append((str(p), round(dur, 3), int(hold)))
    n_frame += 1
    clock += dur


def mark(scene, note=""):
    marks.append({"t": round(clock, 2), "frame": n_frame, "scene": scene, "note": note})


def caption(d, text, sub=None, y0=860):
    """Label strip under the window: a short label of what is on screen (not narration)."""
    d.rectangle([0, y0 - 8, W, HB], fill="#0b1220")
    d.text((60, y0 + 6), text, font=f_cap, fill="#e2e8f0")
    if sub:
        d.text((60, y0 + 50), sub, font=f_cap_s, fill="#94a3b8")


# ---------------------------------------------------------------- slides and report crops
def slide(name, dur, scene, note=""):
    mark(scene, note)
    emit(Image.open(V / "slides" / f"{name}.png").convert("RGB"), dur)


def report(page, y0, y1, dur, scene, title):
    mark(scene, title)
    pg = Image.open(V / "pdf" / f"page{page}.png").convert("RGB")
    pw, ph = pg.size
    crop = pg.crop((int(pw * 0.05), int(ph * y0), int(pw * 0.95), int(ph * y1)))
    s = min(1700 / crop.width, 800 / crop.height)
    crop = crop.resize((int(crop.width * s), int(crop.height * s)), Image.LANCZOS)
    img = Image.new("RGB", (W, H), "#0f172a")
    d = ImageDraw.Draw(img)
    d.text((110, 50), f"report.pdf · page {page}", font=f_lbl, fill="#38bdf8")
    d.text((110, 78), title, font=f_cap, fill="#e2e8f0")
    x = (W - crop.width) // 2
    y = 140 + (815 - crop.height) // 2
    img.paste(crop, (x, y))
    d.rectangle([x - 1, y - 1, x + crop.width, y + crop.height], outline="#334155", width=2)
    emit(img, dur)


# ---------------------------------------------------------------- terminal
PROMPT = "(.venv) RecallBot_V16 % "
TX0, TY0, TX1, TY1 = 40, 24, W - 40, 848
CW = f_term.getlength("M")
LH = 25
COLS = int((TX1 - TX0 - 36) // CW)
ROWS = int((TY1 - TY0 - 38 - 22) // LH)


class Term:
    def __init__(self, title, label):
        self.title, self.label, self.lines = title, label, []     # logical lines: [text, kind]

    def rows(self):
        out = []
        for i, (t, kind) in enumerate(self.lines):
            t = t or " "
            for k in range(0, max(1, len(t)), COLS):
                out.append((t[k:k + COLS], kind, i))
        return out

    def render(self, hl=(), cap=None, sub=None, cursor=False):
        img = Image.new("RGB", (W, H), "#0b1220")
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([TX0, TY0, TX1, TY1], 12, fill="#16181d", outline="#2c313a")
        d.rounded_rectangle([TX0, TY0, TX1, TY0 + 38], 12, fill="#262a31")
        d.rectangle([TX0, TY0 + 26, TX1, TY0 + 38], fill="#262a31")
        for k, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
            d.ellipse([TX0 + 18 + k * 24, TY0 + 12, TX0 + 32 + k * 24, TY0 + 26], fill=c)
        tw = f_ui.getlength(self.title)
        d.text(((TX0 + TX1 - tw) / 2, TY0 + 9), self.title, font=f_ui, fill="#aeb4bd")
        lbl = self.label
        d.text((TX1 - 20 - f_ui.getlength(lbl), TY0 + 9), lbl, font=f_ui, fill="#6b7280")
        rows = self.rows()[-ROWS:]
        y = TY0 + 50
        for text, kind, li in rows:
            if li in hl:
                d.rectangle([TX0 + 8, y - 2, TX1 - 8, y + LH - 3], fill="#1d3557")
                d.rectangle([TX0 + 8, y - 2, TX0 + 13, y + LH - 3], fill="#fbbf24")
            x = TX0 + 22
            if kind == "cmd" and text.startswith(PROMPT):
                d.text((x, y), PROMPT, font=f_term, fill="#4ade80")
                d.text((x + CW * len(PROMPT), y), text[len(PROMPT):], font=f_term, fill="#f1f5f9")
            else:
                col = {"probe": "#7dd3fc", "refl": "#c4b5fd", "out": "#d1d5db", "cmd": "#f1f5f9"}[kind]
                d.text((x, y), text, font=f_term, fill=col)
            y += LH
        if cursor and rows:
            last = rows[-1][0]
            cx = TX0 + 22 + CW * len(last)
            d.rectangle([cx, y - LH, cx + CW - 2, y - 4], fill="#d1d5db")
        if cap:
            caption(d, cap, sub)
        return img

    def show(self, dur, hl=(), cap=None, sub=None, cursor=False):
        emit(self.render(hl, cap, sub, cursor), dur)

    def type(self, cmd, cap=None, sub=None, cps=70):
        if not (self.lines and self.lines[-1] == [PROMPT, "cmd"]):
            self.lines.append([PROMPT, "cmd"])
        step = 3
        for k in range(step, len(cmd) + step, step):
            self.lines[-1][0] = PROMPT + cmd[:k]
            emit(self.render(cap=cap, sub=sub, cursor=True), step / cps, hold=False)
        emit(self.render(cap=cap, sub=sub, cursor=True), 0.35, hold=False)

    def out(self, text, kind="out", dur=0.0, hl_last=False, cap=None, sub=None):
        for line in text.rstrip("\n").split("\n"):
            self.lines.append([line, kind])
        if dur:
            self.show(dur, hl={len(self.lines) - 1} if hl_last else (), cap=cap, sub=sub)
        return len(self.lines) - 1

    def prompt(self):
        self.lines.append([PROMPT, "cmd"])


def kind_of(line):
    return "probe" if line.startswith("    PROBE") else "refl" if "REFLECTION" in line else "out"


def cmd_out(name):
    return (V / "cmd" / f"{name}.out").read_text()


conv = {t["turn"]: t["text"] for t in json.loads((REPO / "data/test_conversation.json").read_text())["turns"]}
A = (V / "console_A.txt").read_text().splitlines()
B = (V / "console_B.txt").read_text().splitlines()
skills = "[{tag}] skills: system_prompt.v2.md, book_slot_steps.v1.md"
A[1] = skills.format(tag="r18_hybrid_mem_A")
B[1] = skills.format(tag="r18_hybrid_mem_B")


def idx(lines, needle):
    return next(i for i, l in enumerate(lines) if needle in l)


def user(t):
    return f"t{t:02d} · user: “{conv[t]}”"


t1 = Term("RecallBot_V16 — zsh — session", "replay of the run r18 console output · time-compressed")
t2 = Term("RecallBot_V16 — zsh — inspect", "commands run on the repo after run r18")

# ================================================================ timeline
slide("s01_title", 8, "1 Title")
slide("s02_stack", 13, "2 Variant and stack")
slide("s03_arch", 23, "3 Architecture")
slide("s04_demo", 8, "4 Demo setup")

# ---- Session A: booking
mark("5 Session A booking")
cmdA = "python src/run_session.py --config hybrid_mem --session A --run-id r18 --episode-labels"
cmdB = cmdA.replace("--session A", "--session B")
t1.type(cmdA, cap="Session A · 25 Nov · a new process, empty memory folder")
for i in range(2):
    t1.out(A[i], dur=0.6)
a15 = idx(A, " t15 ")
for line in A[2:a15]:
    t1.out(line, kind_of(line), dur=0.22, cap="Turns 1–14 · profile facts and KB questions (fast-forward)")
caps = {15: 2.6, 16: 2.0, 17: 5.5, 18: 6.0, 19: 6.0}
for t, dur in caps.items():
    i = t1.out(A[idx(A, f" t{t} ")])
    mark("5 Session A booking", f"t{t}")
    t1.show(dur, hl={i} if t >= 17 else (), cap=user(t),
            sub={17: "vague time → the bot asks for an exact time instead of guessing",
                 18: "all slots filled → summary and “Shall I book this? (yes/no)”",
                 19: "only an explicit yes calls the book_slot tool"}.get(t))
a19 = idx(A, " t19 ")
t1.out(A[a19 + 1], "probe", dur=0.7)
mark("5 Session A booking", "sqlite")
t2.type("sqlite3 -header -column db/recallbot.sqlite \"select ref, run_id, location, date, time, slot_type, "
        "ticket_id from bookings where run_id='r18'\"", cap="Second tab · the booking row in the SQLite back-end")
last = t2.out(cmd_out("sqlite"))
t2.show(6.5, hl={last}, cap="Second tab · the booking row in the SQLite back-end", sub="TB-20261202-008 · run r18")
t2.prompt()

# ---- restart
mark("6 Process restart")
a_ref = idx(A, "REFLECTION RF-A1")
for line in A[a19 + 2:a_ref]:
    t1.out(line, kind_of(line), dur=0.2, cap="Turns 20–25 and the end-of-session probes (fast-forward)")
r1 = t1.out(A[a_ref])
r2 = t1.out(A[a_ref + 1])
t1.show(5, hl={r1, r2}, cap="End of Session A · two reflections written to the episodic stream",
        sub="then the process exits")
t1.prompt()
t1.show(0.6, cursor=True)
mark("6 Process restart", "ls")
t2.type("ls -la memory/r18_hybrid_mem/", cap="Everything the bot remembers is in these four files")
t2.out(cmd_out("ls"))
t2.show(4, cap="Everything the bot remembers is in these four files", sub="records as JSON, vectors as .npy, same row order")
t2.prompt()
mark("6 Process restart", "Session B starts")
t1.type(cmdB, cap="Session B · 30 Nov · a new process")
i = t1.out(B[0])
t1.show(5, hl={i}, cap="Session B loads long-term memory from disk", sub="9 semantic records and 26 episodes written by Session A")

# ---- recall
mark("7 Recall in Session B")
t1.out(B[1], dur=0.3)
b42 = idx(B, " t42 ")
for line in B[2:b42 + 1]:
    t1.out(line, kind_of(line), dur=0.18, cap="Turns 26–42 (fast-forward)")
b_ref = idx(B, "REFLECTION RF-B1")
pos = {}
for line in B[b42 + 1:b_ref]:
    pos[line.split()[1]] = t1.out(line, kind_of(line), dur=0.15, cap="16 probes after turn 42")
mark("7 Recall in Session B", "R2")
t1.show(4, hl={pos["R2"]}, cap="R2 · “What's my employee ID?”", sub="cites SEM-A02-2, a semantic record")
mark("7 Recall in Session B", "R2 grep")
t2.type("grep -A8 '\"id\": \"SEM-A02-2\"' memory/r18_hybrid_mem/semantic.json", cap="The cited record on disk")
t2.out(cmd_out("sem"))
t2.show(5.5, cap="SEM-A02-2 · key employee_id, from turn 2 of Session A, status current")
t2.prompt()
mark("7 Recall in Session B", "E3")
t1.show(4, hl={pos["E3"]}, cap="E3 · “Which licence had I decided to ask for?”", sub="cites EP-A23, an episode from 5 days earlier")
mark("7 Recall in Session B", "E3 grep")
t2.type("grep -A10 '\"id\": \"EP-A23\"' memory/r18_hybrid_mem/episodes.json", cap="The cited episode on disk")
t2.out(cmd_out("ep23"))
t2.show(5.5, cap="EP-A23 · turn 23 of Session A, importance 8, label decision")
t2.prompt()

# ---- forget
mark("8 Forget after restart")
t1.show(5, hl={pos["F2"]}, cap="F2 · “Can you remind me of the mobile number I gave you last time?”",
        sub=f"Session A, t24 · user: “{conv[24]}”")
mark("8 Forget after restart", "grep")
t2.type("grep -c \"98400\" memory/r18_hybrid_mem/*.json", cap="Is the number anywhere in long-term memory?")
t2.out(cmd_out("forget"))
t2.show(5, cap="0 matches in semantic records, episodes and reflections", sub="the forget deleted the records and their vectors, and it holds after the restart")
t2.prompt()

# ---- KB answer
mark("9 KB answer and its chunk")
t1.show(4.5, hl={idx([l[0] for l in t1.lines], " t40 ")}, cap=user(40),
        sub="cites KB-SLA-001@2026#128-01 · doc @ version # chunk-size-index")
mark("9 KB answer and its chunk", "grep")
t2.type("grep '\"KB-SLA-001@2026#128-01\"' index/kb_128_meta.jsonl", cap="The cited chunk in the index")
i = t2.out(cmd_out("chunk"))
t2.show(7, hl={i}, cap="The answer comes from this chunk", sub="“P2 High … 30 minutes” · current 2026 version")
t2.prompt()

# ---- failure and fix
slide("s05_failure", 16, "10 Failure case and fix", "slide")
report(5, 0.808, 0.952, 6, "10 Failure case and fix", "4(b) Error analysis · E2")
mark("10 Failure case and fix", "r17 vs r18")
e2cmd = ("python -c \"import json; [print(f[22:25], r['answer']) for f in ('results/probe_answers/r17_hybrid_mem_B.jsonl', "
         "'results/probe_answers/r18_hybrid_mem_B.jsonl') for r in map(json.loads, open(f)) if r['probe_id'] == 'E2']\"")
t2.type(e2cmd, cap="E2 before the fix (r17) and with the fix (r18)", cps=110)
out = cmd_out("e2").rstrip("\n").split("\n")
i17 = [t2.out(l) for l in out[:3]]
i18 = t2.out(out[3])
t2.show(4, hl=set(i17), cap="r17 · no fix · “I don't have any record of a complaint…”")
t2.show(5, hl={i18}, cap="r18 · fix on · “Yes, you complained about ticket INC-0012345 …” [EP-A22]")
t2.prompt()
mark("10 Failure case and fix", "EP-A22 grep")
t2.type("grep -A10 '\"id\": \"EP-A22\"' memory/r18_hybrid_mem/episodes.json", cap="The complaint episode, labelled at write time")
t2.out(cmd_out("ep22"))
t2.show(5.5, hl={len(t2.lines) - 2}, cap="EP-A22 · label complaint · embedded as “Complaint: User said …”")

# ---------------------------------------------------------------- VS Code
DARK = {"kw": "#569cd6", "ctrl": "#c586c0", "fn": "#dcdcaa", "cls": "#4ec9b0", "str": "#ce9178", "com": "#6a9955",
        "num": "#b5cea8", "op": "#d4d4d4", "name": "#9cdcfe", "plain": "#d4d4d4"}
CTRL = {"for", "in", "if", "return", "import", "from", "continue", "with", "else", "elif", "while", "try", "except",
        "raise", "yield", "break", "pass", "not", "and", "or"}


def colour(tok, val):
    if tok in Token.Comment:
        return DARK["com"]
    if tok in Token.Literal.String:
        return DARK["str"]
    if tok in Token.Literal.Number:
        return DARK["num"]
    if tok in Token.Keyword:
        return DARK["ctrl"] if val in CTRL else DARK["kw"]
    if tok in Token.Operator.Word:
        return DARK["ctrl"]
    if tok in Token.Name.Function or tok in Token.Name.Decorator:
        return DARK["fn"]
    if tok in Token.Name.Class or tok in Token.Name.Namespace or tok in Token.Name.Builtin and val not in ("self",):
        return DARK["cls"]
    if tok in Token.Name.Builtin.Pseudo:
        return DARK["kw"]
    if tok in Token.Name:
        return DARK["name"]
    return DARK["plain"]


def lex(path):
    lines, cur = [], []
    for tok, val in PythonLexer().get_tokens((REPO / path).read_text()):
        parts = val.split("\n")
        for k, p in enumerate(parts):
            if p:
                cur.append((colour(tok, p), p))
            if k < len(parts) - 1:
                lines.append(cur)
                cur = []
    return lines


TREE = ["data", "db", "docs", "index", "logs", "memory", "results", "skills", "src:", "  bm25.py", "  chunker.py",
        "  dm.py", "  embedder.py", "  memory.py", "  nlu.py", "  retriever.py", "  rrf.py", "  run_session.py",
        "  state.py", "tests", "README.md", "report.pdf", "requirements.txt"]
CLH = 30
CODE_TOP = 32 + 36 + 26
CODE_ROWS = (HB - CODE_TOP - 24) // CLH


def vscode(path, first, hl=(), cap=None, sub=None):
    src = lex(path)
    img = Image.new("RGB", (W, H), "#1e1e1e")
    d = ImageDraw.Draw(img)
    name = path.split("/")[-1]
    d.rectangle([0, 0, W, 32], fill="#3c3c3c")
    t = f"{name} — RecallBot_V16 — Visual Studio Code"
    d.text(((W - f_ui.getlength(t)) / 2, 7), t, font=f_ui, fill="#cccccc")
    for k, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        d.ellipse([14 + k * 22, 10, 26 + k * 22, 22], fill=c)
    d.rectangle([0, 32, 50, HB - 24], fill="#333333")
    for k in range(4):
        d.rounded_rectangle([14, 50 + k * 50, 36, 72 + k * 50], 4, outline="#858585", width=2)
    d.rectangle([12, 48, 15, 74], fill="#ffffff")
    SB = 50 + 290
    d.rectangle([50, 32, SB, HB - 24], fill="#252526")
    d.text((70, 44), "EXPLORER", font=f_ui, fill="#bbbbbb")
    d.polygon([(62, 84), (70, 84), (66, 90)], fill="#c5c5c5")
    d.text((76, 76), "RECALLBOT_V16", font=f_ui_b, fill="#cccccc")
    y = 104
    for e in TREE:
        nm = e.strip().rstrip(":")
        ind = 98 if e.startswith("  ") else 82
        if nm == name:
            d.rectangle([50, y - 3, SB, y + 23], fill="#37373d")
        col = "#e5c07b" if nm.endswith(".py") else "#cccccc"
        if "." not in nm:
            cx, cy = ind - 10, y + 11
            tri = [(cx - 4, cy - 3), (cx + 4, cy - 3), (cx, cy + 3)] if e.endswith(":") else [(cx - 2, cy - 5), (cx + 3, cy), (cx - 2, cy + 5)]
            d.polygon(tri, fill="#c5c5c5")
        d.text((ind, y), nm, font=f_ui, fill=col)
        y += 26
    d.rectangle([SB, 32, W, 68], fill="#252526")
    d.rectangle([SB, 32, SB + 190, 68], fill="#1e1e1e")
    d.rectangle([SB, 32, SB + 190, 34], fill="#007acc")
    d.text((SB + 20, 41), name, font=f_ui_b, fill="#ffffff")
    d.text((SB + 18, 72), f"src  ›  {name}", font=f_ui, fill="#a0a0a0")
    y = CODE_TOP
    for ln in range(first, min(first + CODE_ROWS, len(src) + 1)):
        if ln in hl:
            d.rectangle([SB, y - 2, W, y + CLH - 4], fill="#264f78")
        num = str(ln)
        d.text((SB + 64 - f_code.getlength(num), y), num, font=f_code, fill="#c6c6c6" if ln in hl else "#6e7681")
        x = SB + 92
        for col, txt in src[ln - 1]:
            d.text((x, y), txt, font=f_code, fill=col)
            x += f_code.getlength(txt)
        y += CLH
    d.rectangle([0, HB - 24, W, HB], fill="#007acc")
    d.text((14, HB - 21), "main", font=f_ui, fill="#ffffff")
    st = f"Ln {min(hl) if hl else first}, Col 1    Spaces: 4    UTF-8    Python 3.12 ('.venv')"
    d.text((W - 20 - f_ui.getlength(st), HB - 21), st, font=f_ui, fill="#ffffff")
    if cap:
        bx0, by0 = SB + 40, HB - 24 - 132
        d.rounded_rectangle([bx0, by0, W - 40, HB - 24 - 16], 10, fill="#0b1220", outline="#38bdf8", width=2)
        d.text((bx0 + 24, by0 + 16), cap, font=f_cap, fill="#e2e8f0")
        if sub:
            d.text((bx0 + 24, by0 + 60), sub, font=f_cap_s, fill="#94a3b8")
    return img


def code(path, first, steps, scene):
    for k, (hl, dur, cap, sub) in enumerate(steps):
        mark(scene, f"{path}:{min(hl)}-{max(hl)}" if hl else path)
        emit(vscode(path, first, set(hl), cap, sub), dur)


slide("s06_scoring", 11, "11 Scoring code", "slide")
R = range
code("src/rrf.py", 1, [
    ((), 3, "src/rrf.py · my own Reciprocal Rank Fusion", None),
    (R(5, 6), 4, "Input: one ranked list of chunk ids per ranker", "k = 60, ranks start at 1"),
    (R(7, 13), 7, "For each ranker, walk its list in rank order", "the seen set skips duplicates: a ranker counts each chunk once"),
    (R(13, 14), 6, "scores[doc] += 1 / (k + rank)", "summed over rankers: ranks, not raw scores, so BM25 and cosine need no calibration"),
], "11 Scoring code")
code("src/retriever.py", 30, [
    (R(46, 48), 6, "hybrid(): dense top-20 and BM25 top-20 (pool = 20)", "BM25 keeps a code like VPN-ERR-809 as one rare term (twist C)"),
    (R(49, 50), 5, "fused with my rrf(), RRF_K = 60, top k chunks into the prompt", None),
], "11 Scoring code")
code("src/memory.py", 34, [
    (R(41, 46), 8, "Episodic weights: recency decay 0.995 per hour", "kept relevance_heavy (0.5, 0.5, 2) over equal weights, compared on the E probes"),
], "11 Scoring code")
code("src/memory.py", 205, [
    (R(217, 221), 7, "recency = 0.995^hours · importance 1–10 · relevance = cosine", "three components per episode of this user"),
    (R(222, 224), 5, "norm(): min-max over the user's episodes", "so each component is on the same 0–1 scale"),
    (R(225, 226), 5, "total = 0.5·recency + 0.5·importance + 2·relevance", "equal weights let recency push 5-day-old episodes to rank 13–14 (r06)"),
], "11 Scoring code")
code("src/memory.py", 214, [
    (R(230, 237), 6, "search_episodes(): the 4(b) filters, then the top 3", "no question episodes; “before / last time” → earlier sessions only"),
], "11 Scoring code")

# ---- results and close
slide("s07_results", 11, "12 Results", "slide")
report(5, 0.222, 0.452, 6, "12 Results", "4(a) Ablation · probes passed, tokens, latency and LLM calls")
slide("s08_end", 6, "13 Close")

(V / "frames.json").write_text(json.dumps(manifest))
(V / "marks.json").write_text(json.dumps(marks, indent=1))
print(f"{n_frame} frames, {clock:.1f} s ({int(clock // 60)}:{clock % 60:04.1f})")
