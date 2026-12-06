"""Shorten long pauses in the voice-over and align the narration script to the recognised words.

Writes compact.wav (pauses capped), anchors.json (script units with original start times) and words_aligned.json
(each script word with its original time). Run with numpy available.
"""
import difflib
import json
import re
import sys
import wave
from pathlib import Path

import numpy as np

A = Path(sys.argv[1])               # audio dir
SCRIPT = Path(sys.argv[2])          # narration_script.md
PAUSE_CAP = 0.35

# ---------------------------------------------------------------- pause capping
with wave.open(str(A / "voice.wav")) as w:
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
win = int(sr * 0.01)
n = len(x) // win
db = 10 * np.log10((x[: n * win].reshape(n, win) ** 2).mean(1) + 1e-12)
lo, hi = np.percentile(db, 10), np.percentile(db, 90)
thr = lo + 0.3 * (hi - lo)
silent = db < thr
keep = []                            # (orig_start_sample, orig_end_sample)
i, cur = 0, 0
cap = int(PAUSE_CAP / 0.01)
while i < n:
    if silent[i]:
        j = i
        while j < n and silent[j]:
            j += 1
        if j - i > cap:              # keep cap/2 windows at each side of a long pause
            keep.append((cur, (i + cap // 2) * win))
            cur = (j - cap // 2) * win
        i = j
    else:
        i += 1
keep.append((cur, len(x)))
fade = int(sr * 0.01)
parts = []
for a, b in keep:
    seg = x[a:b].copy()
    if len(seg) > 2 * fade:
        seg[:fade] *= np.linspace(0, 1, fade)
        seg[-fade:] *= np.linspace(1, 0, fade)
    parts.append(seg)
y = np.concatenate(parts)
with wave.open(str(A / "compact.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
starts = np.cumsum([0] + [b - a for a, b in keep])


def to_compact(t):
    """Original time (s) -> compacted time (s)."""
    s = t * sr
    for k, (a, b) in enumerate(keep):
        if s < a:
            return starts[k] / sr
        if s <= b:
            return (starts[k] + s - a) / sr
    return starts[-1] / sr


print(f"voice {len(x) / sr:.1f} s -> pauses capped {len(y) / sr:.1f} s")

# ---------------------------------------------------------------- script units
md = SCRIPT.read_text()
units = []                           # each: {"cue": ..., "text": ...}
for block in re.split(r"\n### ", md)[1:]:
    head = block.split("\n")[0]
    text = " ".join(l[2:] for l in block.split("\n") if l.startswith("> "))
    text = text.replace("“", '"').replace("”", '"')
    # sub-cues inside a block, e.g. "(Session B command)" or "(4:27)", split it into two units
    pieces = re.split(r"\s*\((Session B command|\d:\d\d)\)\s*", text.strip('"').strip())
    units.append({"cue": head, "text": pieces[0].strip().strip('"')})
    for k in range(1, len(pieces), 2):
        units.append({"cue": head + " / " + pieces[k], "text": pieces[k + 1].strip().strip('"')})
for u in units:
    u["text"] = re.sub(r'"\s+"', " ", u["text"]).replace('" "', " ").strip('" ')


def norm(w):
    w = w.lower().replace("’", "'")
    return re.sub(r"[^a-z0-9']", "", w)


swords, sunit = [], []
for k, u in enumerate(units):
    for w in u["text"].split():
        swords.append(w)
        sunit.append(k)
rec = [l.rstrip("\n").split("\t") for l in (A / "words.tsv").read_text().splitlines() if l.strip()]
rwords = [(float(s), float(d), t.strip()) for s, d, t in rec]
sm = difflib.SequenceMatcher(None, [norm(w) for w in swords], [norm(t) for _, _, t in rwords], autojunk=False)
t_of = [None] * len(swords)
for a, b, size in sm.get_matching_blocks():
    for k in range(size):
        t_of[a + k] = (rwords[b + k][0], rwords[b + k][0] + rwords[b + k][1])
matched = sum(1 for t in t_of if t)
print(f"script words {len(swords)}, matched to recognised words {matched} ({matched / len(swords):.0%})")
# interpolate unmatched words between matched neighbours
idx = [k for k, t in enumerate(t_of) if t]
for k in range(len(swords)):
    if t_of[k]:
        continue
    prev = max([j for j in idx if j < k], default=None)
    nxt = min([j for j in idx if j > k], default=None)
    if prev is None:
        t0 = t_of[nxt][0] - 0.3 * (nxt - k)
    elif nxt is None:
        t0 = t_of[prev][1] + 0.3 * (k - prev)
    else:
        f = (k - prev) / (nxt - prev)
        t0 = t_of[prev][1] + f * (t_of[nxt][0] - t_of[prev][1])
    t_of[k] = (t0, t0 + 0.25)
words = [{"w": w, "unit": u, "t0": t[0], "t1": t[1], "c0": to_compact(t[0]), "c1": to_compact(t[1])}
         for w, u, t in zip(swords, sunit, t_of)]
for k, u in enumerate(units):
    ws = [w for w in words if w["unit"] == k]
    u["c_start"], u["c_end"] = ws[0]["c0"], ws[-1]["c1"]
    u["orig_start"] = ws[0]["t0"]
(A / "units.json").write_text(json.dumps(units, indent=1))
(A / "words_aligned.json").write_text(json.dumps(words))
for k, u in enumerate(units):
    print(f"{k:2d} {u['orig_start']:7.1f}  {u['c_start']:7.1f}-{u['c_end']:7.1f}  {u['cue'][:44]:44s} {u['text'][:50]}")
