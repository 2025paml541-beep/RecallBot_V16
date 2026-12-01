# Task 5(a) token economics: monthly cost at V16 scale

5,000 daily users x 1 conversation/day x 42 user turns x 30 days = 150,000 conversations, 6,300,000 user turns per month.
Price row: **GPT-4o (OpenAI), CS3 slide 17**: input $2.50, output $10.00, cached input $1.25 per 1M tokens. Cache minimum 1,024 tokens, 50% off cached input (CS3 slide 18).

## trim (run r04, sessions A, 25 user turns, 17 LLM calls)

| call type | calls per user turn | mean input tokens | mean output tokens | fixed prefix tokens | prefix | cacheable (>= 1,024)? |
|---|---|---|---|---|---|---|
| chat | 0.68 | 1046 | 59 | 397 | skills/system_prompt.v1.md + date line | no |

Per user turn: 711 input + 40 output tokens; per conversation (42 turns): 29,880 input + 1,682 output.

## hybrid_mem (run r07, sessions A+B, 42 user turns, 122 LLM calls)

| call type | calls per user turn | mean input tokens | mean output tokens | fixed prefix tokens | prefix | cacheable (>= 1,024)? |
|---|---|---|---|---|---|---|
| chat | 0.79 | 1451 | 56 | 483 | skills/system_prompt.v2.md + date line | no |
| extract | 0.98 | 277 | 10 | 241 | EXTRACT_PROMPT up to the message | no |
| importance | 1.10 | 121 | 1 | 74 | IMPORTANCE_PROMPT up to the memory | no |
| reflect | 0.05 | 480 | 86 | 14 | REFLECT_PROMPT up to the date | no |

Per user turn: 1567 input + 59 output tokens; per conversation (42 turns): 65,794 input + 2,494 output.

## Monthly cost

| config | scenario | input tokens / month | of which cached | output tokens / month | cost / month (USD) |
|---|---|---|---|---|---|
| trim | no caching | 4,482.1 M | 0.0 M | 252.3 M | $13,728 |
| trim | with caching, prompts as they are | 4,482.1 M | 0.0 M | 252.3 M | $13,728 |
| trim | with caching, reply prefix grown to 1,024 tokens | 7,168.1 M | 4,386.8 M | 252.3 M | $14,959 |
| hybrid_mem | no caching | 9,869.1 M | 0.0 M | 374.1 M | $28,414 |
| hybrid_mem | with caching, prompts as they are | 9,869.1 M | 0.0 M | 374.1 M | $28,414 |
| hybrid_mem | with caching, reply prefix grown to 1,024 tokens | 12,547.0 M | 5,068.8 M | 374.1 M | $28,773 |

Break-even for growing the prefix: a reply prefix of P tokens costs P x $2.50 uncached; grown to 1,024 and cached it costs 1,024 x $1.25, so padding only pays when P > 512. Our reply prefixes: trim 397, hybrid_mem 483 tokens.

Reproduce: `python src/cost_estimate.py --runs trim=r04 hybrid_mem=r07`
