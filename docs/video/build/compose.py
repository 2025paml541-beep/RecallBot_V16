"""Fit the scenes to the voice-over: stretch each scene's held frames to its narration, place the voice clips, and
burn the narration script in as captions. Writes final_frames/, manifest.tsv (frame, seconds) and narration.wav."""
import json
import re
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

V = Path(sys.argv[1])
A = V / "audio"
RATE = 1.25
LEAD, TAIL = 0.15, 0.3
W, H, HB = 1920, 1080, 968

frames = json.loads((V / "frames.json").read_text())          # [path, seconds, hold]
marks = json.loads((V / "marks.json").read_text())
units = json.loads((A / "units.json").read_text())
words = json.loads((A / "words_aligned.json").read_text())

# ---------------------------------------------------------------- anchors: video mark -> first words of narration
PHRASES = {6: "The bot fills", 12: "Everything the bot remembers", 13: "Now Session B, a new", 16: "Here's that record on disk",
           18: "That's an episode from turn 23", 20: "grep finds the number", 22: "That chunk in the index",
           24: "This is the same analysis", 26: "On disk, EP-A22", 29: "It takes one ranked", 30: "For each ranker it",
           31: "Each chunk then gets", 33: "BM25 keeps a code", 36: "norm() min-max", 37: "Then the weighted sum",
           38: "And search_episodes applies"}
UNIT_OF_MARK = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 7: None, 8: 6, 9: 7, 10: 8, 11: 9, 14: 11, 15: 12, 17: 13,
                19: 14, 21: 15, 23: 16, 25: 18, 27: 19, 28: 20, 32: 21, 34: 22, 35: 23, 39: 25, 40: 26, 41: 27}
PHRASES[7] = "At turn 17"


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


wn = [norm(w["w"]) for w in words]


def find_phrase(p, start=0):
    toks = [norm(t) for t in p.split()]
    for k in range(start, len(wn)):
        if wn[k:k + len(toks)] == toks:
            return k
    raise SystemExit(f"phrase not found: {p}")


anchor_word = {}
for m in range(len(marks)):
    if m in PHRASES:
        anchor_word[m] = find_phrase(PHRASES[m])
    elif UNIT_OF_MARK.get(m) is not None:
        anchor_word[m] = next(k for k, w in enumerate(words) if w["unit"] == UNIT_OF_MARK[m])
order = sorted(anchor_word)
assert [anchor_word[m] for m in order] == sorted(anchor_word[m] for m in order), "anchors out of order"

# ---------------------------------------------------------------- voice clips in the stretched recording
with wave.open(str(A / "stretched.wav")) as w:
    sr = w.getframerate()
    voice = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def s_time(c):
    return c / RATE                                   # compacted time -> stretched time


cut = {m: max(0.0, s_time(words[anchor_word[m]]["c0"]) - 0.12) for m in order}
clip_len = {}
for i, m in enumerate(order):
    end = cut[order[i + 1]] if i + 1 < len(order) else len(voice) / sr
    clip_len[m] = end - cut[m]

# ---------------------------------------------------------------- new frame durations
mark_frame = [m["frame"] for m in marks] + [len(frames)]
seg_of_mark = {}                                     # anchored mark -> frame range up to the next anchored mark
for i, m in enumerate(order):
    f0 = mark_frame[m]
    f1 = mark_frame[order[i + 1]] if i + 1 < len(order) else len(frames)
    seg_of_mark[m] = (f0, f1)
dur = [f[1] for f in frames]
for m, (f0, f1) in seg_of_mark.items():
    have = sum(dur[f0:f1])
    need = LEAD + clip_len[m] + TAIL
    if need > have:
        holds = [k for k in range(f0, f1) if frames[k][2]]
        hsum = sum(dur[k] for k in holds)
        for k in holds:
            dur[k] += (need - have) * dur[k] / hsum
start = np.concatenate([[0], np.cumsum(dur)])
total = float(start[-1])

# ---------------------------------------------------------------- narration track
track = np.zeros(int((total + 1) * sr), np.float32)
place = {}
for m in order:
    t0 = start[seg_of_mark[m][0]] + LEAD
    place[m] = t0
    a, n = int(cut[m] * sr), int(clip_len[m] * sr)
    seg = voice[a:a + n]
    track[int(t0 * sr):int(t0 * sr) + len(seg)] += seg
track = track[: int(total * sr)]
with wave.open(str(V / "narration.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())


def video_time(k):
    """Script word k -> time in the final video."""
    m = max(mm for mm in order if anchor_word[mm] <= k)
    return place[m] + s_time(words[k]["c0"]) - cut[m]


# ---------------------------------------------------------------- captions from the script text
f_cap = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 36)
MAXW = 1760


def wrap(text):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f_cap.getlength(t) <= MAXW:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


caps = []                                            # (t0, t1, text)
k = 0
breaks = set(anchor_word.values())
while k < len(words):
    j, text = k, ""
    while j < len(words):
        t = (text + " " + words[j]["w"]).strip()
        if len(wrap(t)) > 2:
            break
        text, j = t, j + 1
        if j < len(words) and (j in breaks or words[j]["unit"] != words[k]["unit"]):
            break
        if re.search(r"[.?!:]$", words[j - 1]["w"]) and len(text) > 45:
            break
    caps.append([video_time(k), None, text, j - 1])
    k = j
for i, c in enumerate(caps):
    last_end = video_time(c[3]) + 0.7
    nxt = caps[i + 1][0] if i + 1 < len(caps) else total
    c[1] = min(nxt, max(last_end, c[0] + 1.2))

# ---------------------------------------------------------------- composite frames with the caption band
OUT = V / "final_frames"
OUT.mkdir(exist_ok=True)
for f in OUT.glob("*.png"):
    f.unlink()
cuts = sorted(set([0.0, total] + list(start) + [c[0] for c in caps] + [c[1] for c in caps]))
cuts = [t for t in cuts if 0 <= t <= total]
cache, manifest = {}, []


def frame_at(t):
    return int(np.searchsorted(start, t, side="right") - 1)


def cap_at(t):
    for i, c in enumerate(caps):
        if c[0] <= t < c[1]:
            return i
    return None


for a, b in zip(cuts, cuts[1:]):
    if b - a < 1e-3:
        continue
    mid = (a + b) / 2
    key = (min(frame_at(mid), len(frames) - 1), cap_at(mid))
    if key not in cache:
        img = Image.open(frames[key[0]][0]).convert("RGB")
        d = ImageDraw.Draw(img)
        d.rectangle([0, HB, W, H], fill="#05080f")
        if key[1] is not None:
            lines = wrap(caps[key[1]][2])
            y = HB + (H - HB - 46 * len(lines)) // 2
            for ln in lines:
                d.text(((W - f_cap.getlength(ln)) / 2, y), ln, font=f_cap, fill="#ffffff")
                y += 46
        p = OUT / f"c{len(cache):05d}.png"
        img.save(p, compress_level=1)
        cache[key] = str(p)
    manifest.append((cache[key], b - a))
(V / "manifest.tsv").write_text("".join(f"{p}\t{d:.4f}\n" for p, d in manifest))
srt = []
for i, (t0, t1, text, _) in enumerate(caps, 1):
    ts = lambda t: f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(t * 1000 % 1000):03d}"
    srt.append(f"{i}\n{ts(t0)} --> {ts(t1)}\n{text}\n")
(V / "captions.srt").write_text("\n".join(srt))
scenes = [(round(float(start[mark_frame[i]]), 1), m["scene"], m["note"]) for i, m in enumerate(marks)]
(V / "final_marks.json").write_text(json.dumps(scenes, indent=1))
print(f"video {total:.1f} s ({int(total // 60)}:{total % 60:04.1f}), {len(caps)} captions, {len(cache)} composite frames")
