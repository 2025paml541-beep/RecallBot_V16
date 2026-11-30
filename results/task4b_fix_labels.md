# Task 4(b) fix test for E2: episode type labels (memory of run r07, labels and embeddings under run r14)

Weights relevance_heavy (0.5, 0.5, 2); stream after Session B; scored at 2026-11-30 10:32. Cosine of the gold episode in brackets.

| variant | E1 gold EP-A19: rank (cosine) | E2 gold EP-A22: rank (cosine) | E3 gold EP-A23: rank (cosine) | t41 gold EP-A22: rank (cosine) | gold in top 3 |
|---|---|---|---|---|---|
| stored text (as run) | 3 (0.32) | 21 (0.18) | 1 (0.40) | 18 (0.26) | 2/4 |
| label prefix at write | 4 (0.30) | 11 (0.26) | 1 (0.43) | 9 (0.36) | 1/4 |
| label prefix + no question episodes | 1 (0.30) | 5 (0.26) | 1 (0.43) | 5 (0.36) | 2/4 |
| + past-session filter when the query says before / last time | 1 (0.30) | 1 (0.26) | 1 (0.43) | 1 (0.36) | 4/4 |

Top 3 per question:

| variant | question | top 3 (id, label, cosine) |
|---|---|---|
| stored text (as run) | E1: What did I book last time, and for what problem? | EP-B32 (question, 0.29), EP-B39 (question, 0.26), EP-A19 (decision, 0.32) |
| stored text (as run) | E2: Did I complain about anything before? | EP-B41 (question, 0.57), EP-B32 (question, 0.26), EP-B29 (fact, 0.19) |
| stored text (as run) | E3: Which licence had I decided to ask for? | EP-A23 (decision, 0.40), EP-B32 (question, 0.22), EP-B40 (question, 0.21) |
| stored text (as run) | t41: Is there any update on the complaint I made last time? | EP-B41 (question, 0.79), EP-B29 (fact, 0.28), EP-B30 (question, 0.30) |
| label prefix at write | E1: What did I book last time, and for what problem? | EP-B32 (question, 0.28), EP-B39 (question, 0.26), EP-B41 (question, 0.25) |
| label prefix at write | E2: Did I complain about anything before? | EP-B41 (question, 0.56), EP-B32 (question, 0.28), EP-B38 (complaint, 0.30) |
| label prefix at write | E3: Which licence had I decided to ask for? | EP-A23 (decision, 0.43), EP-B32 (question, 0.26), EP-B40 (question, 0.25) |
| label prefix at write | t41: Is there any update on the complaint I made last time? | EP-B41 (question, 0.75), EP-B38 (complaint, 0.41), EP-B29 (fact, 0.27) |
| label prefix + no question episodes | E1: What did I book last time, and for what problem? | EP-A19 (decision, 0.30), EP-A15 (request, 0.25), EP-B38 (complaint, 0.21) |
| label prefix + no question episodes | E2: Did I complain about anything before? | EP-B38 (complaint, 0.30), EP-B27 (fact, 0.21), EP-B29 (fact, 0.18) |
| label prefix + no question episodes | E3: Which licence had I decided to ask for? | EP-A23 (decision, 0.43), EP-A18 (fact, 0.26), RF-B1 (reflection, 0.13) |
| label prefix + no question episodes | t41: Is there any update on the complaint I made last time? | EP-B38 (complaint, 0.41), EP-B29 (fact, 0.27), EP-B27 (fact, 0.29) |
| + past-session filter when the query says before / last time | E1: What did I book last time, and for what problem? | EP-A19 (decision, 0.30), EP-A15 (request, 0.25), RF-A1 (reflection, 0.17) |
| + past-session filter when the query says before / last time | E2: Did I complain about anything before? | EP-A22 (complaint, 0.26), EP-A21 (decision, 0.22), EP-A19 (decision, 0.17) |
| + past-session filter when the query says before / last time | E3: Which licence had I decided to ask for? | EP-A23 (decision, 0.43), EP-A18 (fact, 0.26), RF-B1 (reflection, 0.13) |
| + past-session filter when the query says before / last time | t41: Is there any update on the complaint I made last time? | EP-A22 (complaint, 0.36), EP-A19 (decision, 0.31), EP-A21 (decision, 0.30) |

Labels given by the LLM:

EP-A01 smalltalk, EP-A02 fact, EP-A03 fact, EP-A04 question, EP-A05 fact, EP-A06 question, EP-A08 fact, EP-A09 fact, EP-A10 question, EP-A11 smalltalk, EP-A12 question, EP-A13 fact, EP-A14 fact, EP-A15 request, EP-A16 booking, EP-A17 fact, EP-A18 fact, EP-A19 decision, EP-A20 question, EP-A21 decision, EP-A22 complaint, EP-A23 decision, EP-A24 forget, EP-A25 smalltalk, RF-A1 reflection, RF-A2 reflection, EP-B26 smalltalk, EP-B27 fact, EP-B28 fact, EP-B29 fact, EP-B30 question, EP-B31 fact, EP-B32 question, EP-B33 question, EP-B34 question, EP-B35 smalltalk, EP-B36 question, EP-B37 request, EP-B38 complaint, EP-B39 question, EP-B40 question, EP-B41 question, EP-B42 smalltalk, RF-B1 reflection, RF-B2 reflection
