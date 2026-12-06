"""Write the theory/result slides as 1920x1080 HTML and screenshot them with headless Chrome."""
import subprocess
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;overflow:hidden}
body{background:#0f172a;color:#e2e8f0;font-family:-apple-system,"SF Pro Display","Helvetica Neue",Arial,sans-serif;
     padding:84px 110px;position:relative}
h1{font-size:64px;font-weight:700;letter-spacing:-1px;margin-bottom:10px}
h2{font-size:30px;font-weight:400;color:#94a3b8;margin-bottom:46px}
.kicker{font-size:24px;letter-spacing:3px;text-transform:uppercase;color:#38bdf8;margin-bottom:18px;font-weight:600}
.foot{position:absolute;left:110px;right:110px;bottom:124px;display:flex;justify-content:space-between;
      font-size:20px;color:#64748b;border-top:1px solid #1e293b;padding-top:14px}
.grid{display:grid;gap:22px}
.card{background:#1e293b;border:1px solid #334155;border-radius:16px;padding:24px 28px}
.card .k{font-size:20px;color:#94a3b8;text-transform:uppercase;letter-spacing:1.5px;margin-bottom:8px}
.card .v{font-size:30px;font-weight:600;line-height:1.3}
.card .s{font-size:22px;color:#cbd5e1;margin-top:8px;line-height:1.4}
code,.mono{font-family:Menlo,monospace}
.acc{color:#38bdf8}.amb{color:#fbbf24}.grn{color:#4ade80}.red{color:#f87171}.mut{color:#94a3b8}
table{border-collapse:collapse;width:100%;font-size:25px}
th{color:#94a3b8;font-weight:500;text-align:left;padding:10px 14px;border-bottom:1px solid #334155;font-size:21px;
   text-transform:uppercase;letter-spacing:1px}
td{padding:11px 14px;border-bottom:1px solid #1e293b}
.box{background:#1e293b;border:2px solid #334155;border-radius:14px;padding:16px 18px;text-align:center}
.box b{display:block;font-size:27px;margin-bottom:6px}
.box span{font-size:19px;color:#94a3b8;line-height:1.35;display:block}
.arrow{font-size:40px;color:#475569;display:flex;align-items:center;justify-content:center}
"""

FOOT = ('<div class="foot"><span>RecallBot · PCA MZG517 Mini Project 1 · Variant V16</span>'
        '<span>Karthikeyan B · 2025paml541</span></div>')

slides = {}

slides["s01_title"] = """
<div style="height:100%;display:flex;flex-direction:column;justify-content:center">
<div class="kicker">PCA MZG517 · Mini Project 1 · Variant V16</div>
<h1 style="font-size:120px;letter-spacing:-3px">RecallBot</h1>
<h2 style="font-size:44px;margin-bottom:60px">An IT helpdesk assistant with layered memory</h2>
<div style="display:flex;gap:18px;flex-wrap:wrap">
<span class="card" style="padding:14px 24px;font-size:26px">Corporate IT helpdesk</span>
<span class="card" style="padding:14px 24px;font-size:26px">Twist C · codes and IDs</span>
<span class="card" style="padding:14px 24px;font-size:26px">Hybrid RAG + semantic and episodic memory</span>
</div>
<div style="margin-top:90px;font-size:30px;color:#94a3b8">Karthikeyan B · 2025paml541</div>
</div>"""

slides["s02_stack"] = """
<div class="kicker">1 · Variant, models and setup</div>
<h1>What V16 asks for, and what I used</h1>
<h2>Every number in this video comes from a logged run in <code>logs/calls.jsonl</code></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr)">
<div class="card"><div class="k">Domain and twist</div><div class="v">Corporate IT helpdesk</div>
<div class="s">Twist C: exact codes and IDs, e.g. <code class="amb">VPN-ERR-809</code>, <code class="amb">INC-0012345</code>, <code class="amb">SW-TAB-CRE</code></div></div>
<div class="card"><div class="k">Budget</div><div class="v">k = 6 turns · 4,096 tokens</div>
<div class="s">Context assembled under a fixed token budget; 5,000 daily users for cost and scale</div></div>
<div class="card"><div class="k">LLM (local)</div><div class="v"><code>qwen3.5:9b-mlx</code></div>
<div class="s">Served by Ollama; the same model for every configuration and for the LLM judge</div></div>
<div class="card"><div class="k">Embeddings</div><div class="v">all-MiniLM-L6-v2</div>
<div class="s">384 dimensions, mean pooling, L2-normalised; flat exact index (NumPy)</div></div>
<div class="card"><div class="k">Retrieval (own code)</div><div class="v">BM25 + dense → RRF</div>
<div class="s">My own BM25 and Reciprocal Rank Fusion, k = 60; tested against the CS4 worked examples</div></div>
<div class="card"><div class="k">State and storage</div><div class="v">SQLite + JSON / .npy</div>
<div class="s">Tools read and write SQLite; long-term memory is saved to disk per run</div></div>
</div>""" + FOOT

slides["s03_arch"] = """
<div class="kicker">2 · Architecture</div>
<h1 style="margin-bottom:34px">One user turn through the pipeline</h1>
<div style="display:grid;grid-template-columns:1fr 50px 1fr 50px 1.15fr 50px 1fr 50px 1fr;align-items:stretch">
<div class="box"><b>User turn</b><span>text of turn t</span></div><div class="arrow">→</div>
<div class="box"><b>NLU</b><span>intent + codes and IDs<br><code>nlu.py</code></span></div><div class="arrow">→</div>
<div class="box" style="border-color:#38bdf8"><b>State tracker</b><span>slots, awaiting_confirmation<br><code>state.py</code></span></div><div class="arrow">→</div>
<div class="box" style="border-color:#38bdf8"><b>Dialogue manager</b><span>chooses the action<br><code>dm.py</code></span></div><div class="arrow">→</div>
<div class="box"><b>NLG</b><span>template or LLM reply, with citations</span></div>
</div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:22px;margin-top:30px">
<div class="box"><b class="amb">Tools</b><span>book_slot (only after an explicit yes), get_ticket · SQLite</span></div>
<div class="box"><b class="amb">KB retrieval</b><span>BM25 top-20 + dense top-20 → RRF → top 3 chunks, cited as doc@version#chunk</span></div>
<div class="box"><b class="amb">Memory read</b><span>semantic top 5 · episodic top 3 by recency, importance and relevance</span></div>
<div class="box"><b class="amb">Context assembly</b><span>system, memory, history, knowledge, task within 4,096 tokens</span></div>
</div>
<div class="kicker" style="margin-top:40px;margin-bottom:14px">The four memory types</div>
<div class="grid" style="grid-template-columns:repeat(4,1fr)">
<div class="card"><div class="k">Short-term</div><div class="s">last 6 exchanges + dialogue state · lives in the process</div></div>
<div class="card" style="border-color:#4ade80"><div class="k grn">Semantic · long-term</div><div class="s">facts as key/value records, supersede and forget · <code>semantic.json</code></div></div>
<div class="card" style="border-color:#4ade80"><div class="k grn">Episodic · long-term</div><div class="s">time-stamped events + importance, reflections · <code>episodes.json</code></div></div>
<div class="card"><div class="k">Procedural</div><div class="s">system prompt and booking steps in <code>skills/*.md</code>, loaded at run time</div></div>
</div>""" + FOOT

slides["s04_demo"] = """
<div class="kicker">Demo · run r18</div>
<h1>Two sessions, two processes</h1>
<h2>Session B knows only what Session A wrote to disk</h2>
<div style="display:grid;grid-template-columns:1fr 120px 1fr;align-items:center">
<div class="card"><div class="k">Session A · 25 Nov · turns 1–25</div>
<div class="s" style="font-size:25px">Profile facts · KB questions · tech-bar booking with a confirmation · a complaint · “forget my mobile number”</div>
<div class="mono" style="margin-top:18px;font-size:19px;color:#38bdf8">python src/run_session.py --config hybrid_mem<br>--session A --run-id r18 --episode-labels</div></div>
<div class="arrow" style="flex-direction:column;font-size:24px;color:#94a3b8">process<br>exits<br><span style="font-size:44px">→</span></div>
<div class="card"><div class="k">Session B · 30 Nov · turns 26–42</div>
<div class="s" style="font-size:25px">Updated facts · KB and ticket questions · 16 probes for recall, forget and episodes</div>
<div class="mono" style="margin-top:18px;font-size:19px;color:#38bdf8">python src/run_session.py --config hybrid_mem<br>--session B --run-id r18 --episode-labels</div></div>
</div>
<div class="card" style="margin-top:34px;text-align:center;font-size:26px">
<code class="acc">memory/r18_hybrid_mem/</code> · semantic.json · semantic_vecs.npy · episodes.json · episodes_vecs.npy</div>
""" + FOOT

slides["s05_failure"] = """
<div class="kicker">4(b) · A failure case</div>
<h1 style="font-size:54px">E2 · “Did I complain about anything before?”</h1>
<h2 style="margin-bottom:30px">r07 and r17: <span class="red">“I don't have any record of a complaint…”</span> · the complaint was made at turn 22</h2>
<div style="display:grid;grid-template-columns:1.25fr 1fr;gap:40px">
<div class="card"><div class="k">Ranked episodes for the question (r07, weights 0.5 / 0.5 / 2)</div>
<table><tr><th>rank</th><th>episode</th><th>cosine</th><th>what it is</th></tr>
<tr><td>1</td><td class="mono">EP-B41</td><td>0.57</td><td>the user's own question in Session B</td></tr>
<tr><td>2</td><td class="mono">EP-B32</td><td>0.26</td><td>another question</td></tr>
<tr><td>3</td><td class="mono">EP-B29</td><td>0.19</td><td>a laptop fact</td></tr>
<tr><td class="mut">…</td><td></td><td></td><td></td></tr>
<tr style="background:#3b1d1d"><td class="red">21</td><td class="mono red">EP-A22</td><td class="red">0.18</td><td>“…closed without anyone contacting me. <b>I'm not happy</b> about it.”</td></tr>
</table>
<div class="s" style="margin-top:16px">Retrieval fault, caused at memory write: “not happy” shares no words with “complain”, and the question's own echo outranks it.</div></div>
<div class="card" style="border-color:#4ade80"><div class="k grn">Fix · tested offline in r14, live in r18</div>
<div class="s" style="font-size:24px;line-height:1.55">
1. <b>Write:</b> the LLM labels each episode's type, and the embedded text starts with it: <code>Complaint: User said …</code><br>
2. <b>Read:</b> episodes labelled <code>question</code> are not candidates<br>
3. <b>Read:</b> “before / last time” searches earlier sessions only</div>
<table style="margin-top:18px;font-size:23px"><tr><th>variant</th><th>EP-A22 rank</th></tr>
<tr><td>stored text</td><td class="red">21</td></tr><tr><td>+ type label</td><td>11</td></tr>
<tr><td>+ no question episodes</td><td>5</td></tr><tr><td>+ past-session filter</td><td class="grn"><b>1</b></td></tr></table>
</div></div>""" + FOOT

slides["s06_scoring"] = """
<div class="kicker">3 · Scoring code, in theory</div>
<h1 style="margin-bottom:50px">Two scores I wrote myself</h1>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:40px">
<div class="card" style="padding:36px"><div class="k acc">Reciprocal Rank Fusion · <code>src/rrf.py</code></div>
<div class="mono" style="font-size:38px;margin:26px 0">RRF(d) = Σ<sub>r</sub> 1 / (60 + rank<sub>r</sub>(d))</div>
<div class="s" style="font-size:25px;line-height:1.55">• rankers: dense top-20 and BM25 top-20<br>• ranks, not raw scores: no calibration of BM25 against cosine<br>
• a code matched by BM25 can lift a chunk the embeddings missed (twist C)</div></div>
<div class="card" style="padding:36px"><div class="k acc">Episodic score · <code>src/memory.py</code></div>
<div class="mono" style="font-size:30px;margin:26px 0;line-height:1.5">score = 0.5·n(recency)<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;+ 0.5·n(importance)<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;+ 2·n(relevance)</div>
<div class="s" style="font-size:25px;line-height:1.55">• recency = 0.995<sup>hours</sup> · importance 1–10 from the LLM · relevance = cosine<br>
• n(·) = min-max over the user's episodes<br>• equal weights pushed 5-day-old episodes to rank 13–14 (r06)</div></div>
</div>""" + FOOT

slides["s07_results"] = """
<div class="kicker">4 and 5 · Results</div>
<h1 style="margin-bottom:40px">What each memory layer buys, and what it costs</h1>
<div style="display:grid;grid-template-columns:1.2fr 1fr;gap:40px">
<div class="card"><div class="k">4(a) Ablation · probes passed of 21 (manual verdicts)</div>
BARS
<div class="s" style="margin-top:14px">input tokens per user turn: 751 · 883 · 1,323 · 1,544 · surprise probes (r11): 5/5</div></div>
<div class="grid">
<div class="card"><div class="k">5(a) Monthly cost · GPT-4o row · 6.3 M turns</div>
<div class="v">trim <span class="acc">$13,728</span> · hybrid_mem <span class="amb">$28,414</span></div>
<div class="s">Fixed prefixes are 397 and 483 tokens, under the 1,024 cacheable minimum</div></div>
<div class="card"><div class="k">5(b) Index after one year · 102 M vectors</div>
<div class="v">HNSW M=16, ef_search 64</div>
<div class="s">recall@3 0.98 at 0.07 ms (flat: 1.73 ms) · shard memory by user</div></div>
</div></div>""" + FOOT
bars = ""
for name, n, col in (("no_rag", 4, "#64748b"), ("hybrid", 11, "#38bdf8"), ("hybrid_sem", 17, "#818cf8"), ("hybrid_mem", 20, "#4ade80")):
    bars += (f'<div style="display:flex;align-items:center;gap:18px;margin:18px 0"><div class="mono" style="width:190px;font-size:24px">{name}</div>'
             f'<div style="height:46px;width:{n * 30}px;background:{col};border-radius:8px"></div>'
             f'<div style="font-size:30px;font-weight:700">{n}/21</div></div>')
slides["s07_results"] = slides["s07_results"].replace("BARS", bars)

slides["s08_end"] = """
<div style="height:100%;display:flex;flex-direction:column;justify-content:center">
<div class="kicker">Thank you</div>
<h1 style="font-size:96px">RecallBot · V16</h1>
<h2 style="font-size:34px;margin-top:20px;line-height:1.6">Code, data, logs and runs: README.md · report.pdf<br>
Demo run r18 · every call in <code>logs/calls.jsonl</code></h2>
<div style="margin-top:40px;font-size:30px;color:#94a3b8">Karthikeyan B · 2025paml541</div></div>"""

for name, body in slides.items():
    html = OUT / f"{name}.html"
    html.write_text(f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
    subprocess.run([CHROME, "--headless=new", f"--screenshot={OUT / (name + '.png')}", "--window-size=1920,1080",
                    "--hide-scrollbars", "--force-device-scale-factor=1", "--virtual-time-budget=2000", str(html)],
                   check=True, capture_output=True)
    print("slide", name)
