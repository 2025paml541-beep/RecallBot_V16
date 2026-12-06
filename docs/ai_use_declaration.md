# Appendix A: AI-use declaration (Task 6b)

Karthikeyan B, 2025paml541, variant V16. The full dated log is in `docs/AI_USE_LOG.md`.

## Tools used, and what for

| Tool | What for |
|---|---|
| **Claude Code** (Anthropic), the AI coding assistant | Writing and debugging the code in `src/` and `tests/` (BM25, RRF, chunker, retriever, NLU, state tracker, dialogue manager, memory, evaluation scripts). Drafting the 17 fictional knowledge-base documents in `data/kb/`, the test conversation, kb_questions and probes. Drafting the probe verdicts, the 12 reference rubric ratings and the write-ups for Tasks 3-5. Making the demo video (Task 6a): the slides, the views of the source files and report pages, the terminal replay of run r18's recorded output, fitting my recorded narration to the scenes (pauses shortened, 1.25× speed) and the captions. The narration is my own voice; the visuals are rendered from the repo's files, not a screen capture. |
| **Ollama, `qwen3.5:9b-mlx`** (local) | The bot's chat model in every configuration, and the LLM judge for the rubric (Task 4a). This is the system under test, not an assistant. |

I reviewed the AI-drafted work before using it. I checked every probe verdict and reference rating myself and
confirmed them, which is why they are recorded as `judged_by = manual`. All logs and results were produced by the
code at run time. None were typed or edited by hand, and aborted or superseded runs are left in `logs/calls.jsonl`.

## A case where the AI's suggestion was wrong

**What it suggested.** For the Task 4(a) LLM judge, the AI wrote a judge prompt that gave the judge the knowledge
chunks and memories from the reply's prompt as its evidence for groundedness. Tool results were not included.

**How I found out.** The first judge run (r10) gave groundedness 1 ("invented") to every ticket-status reply, for
example the t37 reply "INC-0012388 (P3, DEV-HW): Repeated blue screen 0x0000007E. Status: In progress." That
reply is copied word for word from the `get_ticket` database read, so it is fully grounded. The agreement table in
`results/task4_rubric_r10.md` showed it: 0 of 12 exact matches with my ratings on groundedness. The largest
disagreements in its list were turn 37 in all four configurations: I rated it 5, and the judge gave 1 because the
ticket details were "not present in the provided evidence".

**What I changed.** `src/rubric.py` now adds the tool result (`[tool get_ticket result] ...`) and the booking state
(`[dialogue state] slots=... awaiting_confirmation=...`) to the judge's evidence. I reran the judge as r12:
t37 no longer disagrees. Groundedness agreement rose to 4/12 exact and 10/12 within one point, and overall
agreement within one point rose from 39/48 to 43/48 (`results/task4_rubric_r12.md`). r10 is kept in the log and reported as superseded.

**Other cases, in brief** (details in the log):
- An embedder call to a sentence-transformers function that no longer exists crashed run r01.
- A first prompt made the bot give the fallback sentence on every turn (r03, fixed in r04).
- Ollama's structured JSON output is not supported by this model (r05).
- A wrong "upper bound" claim about HNSW recall on random padding (r15, corrected in r16).
