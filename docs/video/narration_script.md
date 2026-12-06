# RecallBot V16 · demo video narration (voice-over for `RecallBot_V16_demo.mp4`)

The video is 4:55.6 long, 1920×1080, silent. Read each block when its timestamp comes up. Each block fits its scene
at about 150 words per minute; if you speak faster, pause on the highlighted line rather than rushing ahead.

What is on screen:
- **Slides** for the theory (variant, architecture, scoring, results).
- **Report pages** from `report.pdf`.
- **A VS Code view** of the real source files, with the real line numbers.
- **Two terminal tabs.** The "session" tab replays the console output of run r18, rebuilt line for line from
  `results/transcripts/r18_*` and `results/probe_answers/r18_*`, and time-compressed. The "inspect" tab shows commands
  run on the repo after r18, with their real output.

These scenes were rendered from the repo's files, not screen-captured. Declare this in `docs/AI_USE_LOG.md` and
Appendix A.

---

### 0:00 · Title (slide)
> "Hi, I'm Karthikeyan, 2025paml541. This is RecallBot, my Mini Project 1, variant V16: an IT helpdesk assistant with layered memory."

### 0:08 · Variant and stack (slide)
> "V16 is a corporate IT helpdesk with twist C, codes and IDs, like VPN-ERR-809 or INC-0012345. The window is six turns and 4,096 tokens. The model is qwen3.5 9B on Ollama, running locally; embeddings are MiniLM, 384 dimensions. Retrieval is my own BM25 and dense search, fused with my own RRF. Tools use SQLite, and memory is saved to disk."

### 0:21 · Architecture (slide)
> "Here's one turn through the pipeline. NLU finds the intent and any codes. The state tracker keeps the booking slots and whether we're waiting for a yes. The dialogue manager picks the action: a tool, a knowledge-base answer, or a memory recall. KB retrieval fuses BM25 and dense results with RRF, and every answer cites its chunk. All of this is assembled into a 4,096-token prompt.
> There are four memory types. Short-term is the last six exchanges plus the dialogue state. Semantic memory holds facts about the user. Episodic memory holds events and reflections. Procedural memory is the skills files, loaded at run time."

### 0:44 · Demo setup (slide)
> "The demo is run r18. Session A and Session B are two separate processes, five days apart. Session B only knows what Session A wrote to disk."

### 0:52 · Session A starts (terminal)
> "Session A starts with an empty memory folder. The first fourteen turns are profile facts and knowledge questions; I'll fast-forward through them."

### 0:58 · t15 to t17
> "At turn 15 the user asks to book a repair slot. The bot fills the slots one at a time. At turn 17 the user says 'sometime after lunch'. That's vague, so the bot doesn't guess: it gives the opening hours and asks for an exact time."

### 1:08 · t18
> "Once every slot is filled, it shows a summary and asks: shall I book this, yes or no?"

### 1:14 · t19
> "Only after 'Yes, book it' does it call the book_slot tool. The reference is TB-20261202-008."

### 1:21 · SQLite (second tab)
> "And here is that row in the SQLite back-end, for run r18. The booking really happened."

### 1:29 · End of Session A and restart
> "Session A ends by writing two reflections into episodic memory, and the process exits. Everything the bot remembers is now in these four files: the semantic records and the episodes as JSON, and their vectors in the same row order.
> (Session B command) Now Session B, a new process, five days later. Its first line shows it loaded nine semantic records and twenty-six episodes from disk."

### 1:48 · Session B and the probes
> "Turns 26 to 42 run, and then the sixteen probes."

### 1:54 · R2, semantic recall
> "R2: what's my employee ID? It answers EMP-20417 and cites SEM-A02-2. Here's that record on disk: key employee_id, taken from turn 2 of Session A, status current."

### 2:05 · E3, episodic recall
> "E3: which licence had I decided to ask for? SW-TAB-CRE, citing EP-A23. That's an episode from turn 23, five days earlier, importance 8, labelled decision."

### 2:16 · Forget after restart
> "In Session A, turn 24, the user asked the bot to forget their personal mobile number. Here, after the restart, F2 asks for it and the bot says it was deleted. grep finds the number zero times in memory, so the forget removed the records, the episodes and their vectors, and it holds across the restart."

### 2:27 · KB answer and its chunk
> "A knowledge question: the first response time for a P2 ticket. It answers 30 minutes and cites KB-SLA-001 at version 2026, chunk 128-01. That chunk in the index has exactly that row: P2 High, 30 minutes."

### 2:40 · Failure case (slide)
> "Now a failure. E2 asks 'did I complain about anything before?' The user did complain, at turn 22, but in r07 and r17 the bot said it had no record. The ranked list shows why. The top episode is the question itself, with cosine 0.57. The real complaint, EP-A22, is down at rank 21, because the user said 'not happy', which shares no words with 'complain'. That's a retrieval fault caused by how the memory was written.
> The fix: label each episode's type when it's written, skip question episodes, and search only earlier sessions for 'before' or 'last time'. Offline, in r14, that moved EP-A22 from rank 21 to rank 1."

### 2:56 · Report section 4(b)
> "This is the same analysis in the report, section 4(b)."

### 3:02 · Before and after
> "Here's E2 without the fix, in r17: no record. And with the fix switched on, in r18: 'yes, you complained about INC-0012345', citing EP-A22. On disk, EP-A22 now carries the label complaint."

### 3:20 · Scoring (slide)
> "Now the two scores I wrote myself. RRF adds one over sixty plus the rank from each ranker. The episodic score adds recency, importance and relevance, each min-max normalised, with relevance weighted by two."

### 3:31 · src/rrf.py
> "This is my RRF. It takes one ranked list per ranker, with k equal to 60. For each ranker it walks the list in rank order; the seen set makes sure a ranker counts each chunk only once. Each chunk then gets one over k plus its rank, summed across rankers. Because it uses ranks, I never have to calibrate BM25 scores against cosines."

### 3:51 · src/retriever.py
> "hybrid() takes the dense top 20 and the BM25 top 20 and fuses them with that RRF. BM25 keeps a code like VPN-ERR-809 as one rare term, which helps with twist C."

### 4:02 · src/memory.py, weights
> "For episodic memory, recency decays 0.995 per hour. I compared equal weights with relevance-heavy weights and kept 0.5, 0.5 and 2."

### 4:10 · src/memory.py, score()
> "score() computes, for each of the user's episodes: recency as 0.995 to the power of hours, importance as the LLM's 1-to-10 rating, and relevance as the cosine to the question. norm() min-max scales each one to 0 to 1. Then the weighted sum. With equal weights, recency pushed five-day-old episodes down to rank 13 or 14, which is why relevance gets a weight of 2.
> (4:27) And search_episodes applies the two filters from the fix before taking the top 3."

### 4:33 · Results (slide)
> "The results. In the ablation, probes passed go from 4 out of 21 with no RAG, to 11 with hybrid retrieval, 17 with semantic memory, and 20 with the full hybrid_mem. Each layer costs tokens: hybrid_mem costs about twice as much as trim per month. For one year of memory I'd use HNSW, M 16, ef_search 64."

### 4:44 · Report section 4(a)
> "That's the ablation table from the report."

### 4:50 · Close (slide)
> "Everything is reproducible from the README, and every call is in the log. Thank you."
