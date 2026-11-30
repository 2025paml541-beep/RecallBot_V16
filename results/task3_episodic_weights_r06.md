# Task 3(d) episodic weightings, run r06 (stream after Session B, 45 entries, scored at 2026-11-30 10:32)

score = w_rec * recency + w_imp * importance + w_rel * relevance, each min-max normalised over the stream; recency = 0.995^hours.

| weighting (rec, imp, rel) | question | top 3 (id: score, recency, importance, cosine) | gold | gold rank | gold in top 3 |
|---|---|---|---|---|---|
| equal (1.0, 1.0, 1.0) | E1: What did I book last time, and for what problem? | EP-B32: 2.68, 1.00, 8, 0.29<br>EP-B41: 2.66, 1.00, 9, 0.24<br>EP-B39: 2.60, 1.00, 8, 0.26 | EP-A19 | 13 | no |
| equal (1.0, 1.0, 1.0) | E2: Did I complain about anything before? | EP-B41: 2.89, 1.00, 9, 0.57<br>EP-B32: 2.20, 1.00, 8, 0.26<br>EP-B29: 2.18, 1.00, 9, 0.19 | EP-A22 | 22 | no |
| equal (1.0, 1.0, 1.0) | E3: Which licence had I decided to ask for? | EP-B32: 2.32, 1.00, 8, 0.22<br>EP-B29: 2.20, 1.00, 9, 0.14<br>EP-B40: 2.18, 1.00, 7, 0.21 | EP-A23 | 14 | no |
| equal (1.0, 1.0, 1.0) | t41: Is there any update on the complaint I made last time? | EP-B41: 2.89, 1.00, 9, 0.79<br>EP-B29: 2.17, 1.00, 9, 0.28<br>EP-B39: 2.05, 1.00, 8, 0.27 | EP-A22 | 21 | no |
| relevance_heavy (0.5, 0.5, 2.0) | E1: What did I book last time, and for what problem? | EP-B32: 2.71, 1.00, 8, 0.29<br>EP-B39: 2.54, 1.00, 8, 0.26<br>EP-A19: 2.50, 0.55, 10, 0.32 | EP-A19 | 3 | yes |
| relevance_heavy (0.5, 0.5, 2.0) | E2: Did I complain about anything before? | EP-B41: 2.94, 1.00, 9, 0.57<br>EP-B32: 1.74, 1.00, 8, 0.26<br>EP-B29: 1.54, 1.00, 9, 0.19 | EP-A22 | 21 | no |
| relevance_heavy (0.5, 0.5, 2.0) | E3: Which licence had I decided to ask for? | EP-A23: 2.39, 0.55, 8, 0.40<br>EP-B32: 1.98, 1.00, 8, 0.22<br>EP-B40: 1.87, 1.00, 7, 0.21 | EP-A23 | 1 | yes |
| relevance_heavy (0.5, 0.5, 2.0) | t41: Is there any update on the complaint I made last time? | EP-B41: 2.94, 1.00, 9, 0.79<br>EP-B29: 1.52, 1.00, 9, 0.28<br>EP-B30: 1.45, 1.00, 7, 0.30 | EP-A22 | 18 | no |

| weighting | gold episode in top 3 |
|---|---|
| equal | 0/4 |
| relevance_heavy | 2/4 |
