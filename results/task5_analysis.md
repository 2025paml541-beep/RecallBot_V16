# Task 5 cost and scale (V16: 5,000 daily users, 42-turn conversations)

Sources:
- `results/task5_cost.md`: `python src/cost_estimate.py --runs trim=r04 hybrid_mem=r07`
- `results/task5_index.md`: `python src/index_sizing.py --run-id r16 --memory-run r07`. r15 is the same benchmark
  with a wrong recall caveat and sizes rounded to GB, superseded.

## 5(a) Token economics

**Price row:** CS3 slide 17, **GPT-4o (OpenAI)**:
- input: $2.50 per 1M tokens
- output: $10.00 per 1M tokens
- cached input: $1.25 per 1M tokens

The caching rules are from CS3 slide 18: the cached prefix must be at least 1,024 tokens, and OpenAI discounts
cached input by 50%. This row was chosen because it is the only one on the slide with a stated cached-input price,
not an indicative "*" figure.

**Volume:** 5,000 users × 1 conversation per day × 42 user turns × 30 days = 150,000 conversations, or 6.3 M user
turns, per month.

Tokens per user turn are measured from `logs/calls.jsonl`. They cover every LLM call made for the turn: the reply,
plus fact extraction, importance and reflection for hybrid_mem. trim is from Task 2 run r04 (Session A, 25 turns);
hybrid_mem is from r07 (Sessions A and B, 42 turns).

| | trim (r04) | hybrid_mem (r07) |
|---|---|---|
| LLM calls per user turn | 0.68 | 2.92 (reply 0.79, extract 0.98, importance 1.10, reflect 0.05) |
| input + output tokens per user turn | 711 + 40 | 1,567 + 59 |
| per conversation (42 turns) | 29,880 + 1,682 | 65,794 + 2,494 |
| **monthly cost, no caching** | **$13,728** | **$28,414** |
| monthly cost, caching, prompts as they are | $13,728 (nothing reaches 1,024) | $28,414 |
| monthly cost, caching, reply prefix grown to 1,024 | $14,959 | $28,773 |

hybrid_mem costs 2.1× trim. About 26% of its input comes from the two memory-write calls (extraction 271 and
importance 133 tokens per turn), and the rest from the longer reply prompt (memory block plus KB chunks).

**Does the prefix reach the minimum cacheable length? No.** The fixed prefix is the part that is the same for every
user on a given day. For the reply call that is the skill file plus the date line; the user id is the first
per-user text.
- **trim** (`system_prompt.v1.md`): 397 tokens.
- **hybrid_mem** (`system_prompt.v2.md`): 483 tokens.
- **The memory-call templates:** extraction 241, importance 74, reflection 14.

All of them are below 1,024, so caching gives nothing as the prompts stand.

**What I would change.**
1. **Don't pad the prefix just to reach the minimum.** With a 50% discount, a P-token prefix costs P × $2.50
   uncached, or 1,024 × $1.25 when grown to 1,024 and cached, so growing it only pays when P > 512. Ours are 397
   and 483, and padding makes both configurations dearer: +$1,231 for trim and +$359 for hybrid_mem per month.
2. **Grow it only with content that improves answers anyway.** If few-shot examples of grounded, cited answers are
   added to the system prompt, or the booking step list (`skills/book_slot_steps.v1.md`) is moved into it, put them
   in the static part, before the date and user id. Once the prefix passes 1,024 tokens it is cached at half price,
   so the extra quality costs about half as much as it would uncached. The order is already right: static first,
   then state, memory, history and the question. The TTL is no problem: 5,000 users make reply calls every few
   seconds, so the cache stays warm.
3. **For hybrid_mem, the larger saving is not caching.** Fold the importance rating into the extraction call: one
   call per turn instead of two, and one less copy of the user's message. Also skip both calls on turns that the
   NLU already marks as small talk.

## 5(b) Vector index sizing

**After one year.** 5,000 users × 365 conversations, at the write rates measured in r07:
- **Semantic:** 12 records per conversation. That is an upper bound, because the test conversation plants 16 facts
  in 42 turns.
- **Episodic:** 42 episodes plus 2 reflections per conversation.

| store | vectors |
|---|---|
| knowledge base (kb_128 chunks) | 70 |
| semantic memory | 21,900,000 |
| episodic memory | 80,300,000 |
| **total** | **≈ 102.2 M** |

**Memory, using the CS3 per-vector formula** (slides 48-49), with MiniLM vectors of d = 384:

| index | bytes per vector | one year |
|---|---|---|
| flat float32 | 384 × 4 = 1,536 | 157 GB |
| HNSW M=16 | 1,536 + 2·16·4 + 1 = 1,665 | 170 GB |

The measured faiss HNSW index on 100,000 vectors is 168 MB, or about 1,680 bytes per vector. That is within 1% of
the formula; the difference is the upper-layer links. Per user it is about 20,440 memory vectors a year, 31 MB flat.

**Measured on this machine** (faiss 1.16, one thread, one query at a time): N = 100,000 vectors, made of the 70 KB
vectors padded with random unit vectors. The queries are the 30 kb_questions, 600 timed queries per row.
- **Flat (exact):** median latency 1.73 ms, p95 1.87 ms.
- **HNSW, M=16:**

  | ef_search | median ms | recall@3 | recall@10 |
  |---|---|---|---|
  | 16 | 0.019 | 0.83 | 0.80 |
  | 32 | 0.031 | 0.91 | 0.88 |
  | **64** | **0.069** | **0.98** | **0.92** |
  | 128 | 0.184 | 0.98 | 0.93 |

- **M=32** reaches recall@3 = 1.00 at ef_search 128 (0.39 ms), but builds twice as slowly (77 s against 39 s) and is
  8% larger.

**Recommendation: HNSW, M = 16, ef_search = 64 (efConstruction 200).**
- **Why this setting:** on our measurement it keeps 98% of the exact top-3, which is what the bot puts in the
  prompt, at 0.07 ms, 25× faster than flat. Raising ef_search beyond 64 costs latency without improving recall@3.
  M = 32 buys the last 2% of recall at twice the build time and more memory.
- **Partition by user, at this scale:** a single 102 M-vector index needs about 170 GB of RAM. But memory retrieval
  always filters on the user field, so in practice I would shard the memory index by user.
- **Within one user's store:** about 20 k vectors a year is small enough for exact flat search. That is about
  0.35 ms by linear scaling of the measured 1.73 ms at 100 k, with recall 1.0.
- **Where HNSW belongs:** HNSW with M = 16 and ef_search = 64 is the index for any shared store. The knowledge base
  (70 vectors) stays flat.

**Caveat:** the padding vectors are random. They have no cluster structure, which makes graph navigation hard,
while the true neighbours are the 70 real KB vectors. Recall on a real store of similar memories could be higher or
lower. Latency depends on N, d, M and ef_search, so it carries over.
