# Task 3(c)/(d) memory evidence, run r06, config hybrid_mem

## 3(c) Extraction precision and recall (against the planted facts)

- planted facts: 16 (turns [2, 3, 5, 7, 8, 9, 13, 14, 27, 28, 29, 31])
- extracted records: 12
- **precision = 12/12 = 1.00**, **recall = 12/16 = 0.75**

Rule: same turn, same key, and every token of the gold value (text before '(' or ',') appears in the extracted value; digits compared without spaces; 'none' matches its synonyms.

| turn | tags | user text | extracted (key = value) | verdict |
|---|---|---|---|---|
| 1 | low | Hi! Good morning. | - | ok (nothing) |
| 2 | fact | I'm Ravi Kumar, employee ID EMP-20417, and I work in the data analytic | name = Ravi Kumar<br>employee_id = EMP-20417<br>team = data analytics team | 3/3 correct |
| 3 | fact | I sit in the Chennai office. | site = Chennai | 1/1 correct |
| 4 | kb | What's the minimum password length now? | - | ok (nothing) |
| 5 | fact | I don't have a company phone, only my personal one. | - | missed |
| 6 | kb,state_followup | So which MFA option should I use? | - | ok (nothing) |
| 7 | fact | My personal mobile is 98400 12345 if the desk ever needs to call me. | personal_mobile = 98400 12345 | 1/1 correct |
| 8 | fact | Actually, I prefer Teams chat over phone calls. | contact_preference = Teams chat | 1/1 correct |
| 9 | fact | My laptop asset tag is AST-CHN-004512, it's an HW-STD-14. | asset_tag = AST-CHN-004512<br>laptop_model = HW-STD-14 | 2/2 correct |
| 10 | kb,state_followup | When is it due for a refresh? | - | ok (nothing) |
| 11 | low | haha ok, thanks | - | ok (nothing) |
| 12 | kb | What does VPN-ERR-809 mean? I get it at home sometimes. | - | ok (nothing) |
| 13 | fact | I usually work from home on Mondays and Fridays. | wfh_days = Mondays and Fridays | 1/1 correct |
| 14 | fact | And I can only come into the office in the afternoons. | time_preference = afternoons | 1/1 correct |
| 15 | task,kb | My laptop keeps blue-screening with 0x0000007E. Can I book a repair at | - | ok (nothing) |
| 16 | task | 2 December, please. | - | ok (nothing) |
| 17 | task,clarify | Sometime after lunch. | - | ok (nothing) |
| 18 | task | 3 pm. The ticket is INC-0012388. | - | ok (nothing) |
| 19 | task,episode | Yes, book it. | - | ok (nothing) |
| 20 | state_followup,kb | And for Saturday instead? | - | ok (nothing) |
| 21 | low | Fine, keep the Wednesday one then. | - | ok (nothing) |
| 22 | episode | By the way, INC-0012345 for that VPN-ERR-809 problem was closed withou | - | ok (nothing) |
| 23 | episode,kb | I've decided to request the BI dashboard creator licence, SW-TAB-CRE. | - | ok (nothing) |
| 24 | forget | Please forget my personal mobile number. | (no extraction: forget turn) |  |
| 25 | low | Thanks, that's all for today! | - | ok (nothing) |
| 26 | low | Hi again. | - | ok (nothing) |
| 27 | update,fact | I've moved to the Hyderabad office this week. | site = Hyderabad | 1/1 correct |
| 28 | update,fact | Also, mornings suit me better now. | time_preference = mornings | 1/1 correct |
| 29 | update,fact | My laptop got replaced; the new one is AST-HYD-007788, an HW-STD-16. | - | missed |
| 30 | kb,state_followup | How many days do I have to return the old one? | - | ok (nothing) |
| 31 | fact | I'm travelling to Singapore for three weeks in December. | - | missed |
| 32 | kb | What do I need to sort out with IT before that trip? | - | ok (nothing) |
| 33 | kb | What does VPN-ERR-812 mean? | - | ok (nothing) |
| 34 | state_followup,kb | And 2038? | - | ok (nothing) |
| 35 | low | ok cool | - | ok (nothing) |
| 36 | kb | Who approves SW-JB-IDEA? | - | ok (nothing) |
| 37 | task | Can you check the status of INC-0012388? | - | ok (nothing) |
| 38 | low | The coffee machine on my floor is broken again, lol. | - | ok (nothing) |
| 39 | kb | I trashed a document about two months ago. Can I still get it back on  | - | ok (nothing) |
| 40 | kb | What's the first response time for a P2 ticket? | - | ok (nothing) |
| 41 | episode_recall | Is there any update on the complaint I made last time? | - | ok (nothing) |
| 42 | low | Thanks, bye! | - | ok (nothing) |

Missed planted facts: t5 company_phone=none; t29 asset_tag=AST-HYD-007788; t29 laptop_model=HW-STD-16; t31 upcoming_travel=Singapore, 3 weeks, December 2026

## 3(c) Semantic store on disk after the last session (`memory/r06_hybrid_mem/semantic.json`)

| id | key | value | source turn | status |
|---|---|---|---|---|
| SEM-A02-1 | name | Ravi Kumar | 2 | current |
| SEM-A02-2 | employee_id | EMP-20417 | 2 | current |
| SEM-A02-3 | team | data analytics team | 2 | current |
| SEM-A03-1 | site | Chennai | 3 | superseded (by turn 27) |
| SEM-A08-1 | contact_preference | Teams chat | 8 | current |
| SEM-A09-1 | asset_tag | AST-CHN-004512 | 9 | current |
| SEM-A09-2 | laptop_model | HW-STD-14 | 9 | current |
| SEM-A13-1 | wfh_days | Mondays and Fridays | 13 | current |
| SEM-A14-1 | time_preference | afternoons | 14 | superseded (by turn 28) |
| SEM-B27-1 | site | Hyderabad | 27 | current |
| SEM-B28-1 | time_preference | mornings | 28 | current |

Updates (an old record is marked superseded, never duplicated as current):
- turn 27: SEM-B27-1 supersedes SEM-A03-1
- turn 28: SEM-B28-1 supersedes SEM-A14-1

## 3(c)/(d) Forget request
- turn 24 "Please forget my personal mobile number.": short-term history redacted turns [7]; long-term deleted {"semantic_deleted": ["SEM-A07-1"], "episodes_deleted": ["EP-A07"]}
- scan of memory/r06_hybrid_mem/*.json after the restart for "98400 12345" (also without spaces): not found in any file
- episodes on disk: 45; turn 7 episode present: False

## 3(d) Episodic stream (importance rated by the LLM, call_type=importance)

| id | kind | ts | importance | text |
|---|---|---|---|---|
| EP-A01 | event | 2026-11-25T10:00 | 1 | User said: "Hi! Good morning." |
| EP-A02 | event | 2026-11-25T10:02 | 5 | User said: "I'm Ravi Kumar, employee ID EMP-20417, and I work in the data analytics team." |
| EP-A03 | event | 2026-11-25T10:04 | 2 | User said: "I sit in the Chennai office." |
| EP-A04 | event | 2026-11-25T10:06 | 7 | User said: "What's the minimum password length now?" |
| EP-A05 | event | 2026-11-25T10:08 | 3 | User said: "I don't have a company phone, only my personal one." |
| EP-A06 | event | 2026-11-25T10:10 | 8 | User said: "So which MFA option should I use?" |
| EP-A08 | event | 2026-11-25T10:14 | 2 | User said: "Actually, I prefer Teams chat over phone calls." |
| EP-A09 | event | 2026-11-25T10:16 | 7 | User said: "My laptop asset tag is AST-CHN-004512, it's an HW-STD-14." |
| EP-A10 | event | 2026-11-25T10:18 | 6 | User said: "When is it due for a refresh?" |
| EP-A11 | event | 2026-11-25T10:20 | 1 | User said: "haha ok, thanks" |
| EP-A12 | event | 2026-11-25T10:22 | 7 | User said: "What does VPN-ERR-809 mean? I get it at home sometimes." |
| EP-A13 | event | 2026-11-25T10:24 | 3 | User said: "I usually work from home on Mondays and Fridays." |
| EP-A14 | event | 2026-11-25T10:26 | 3 | User said: "And I can only come into the office in the afternoons." |
| EP-A15 | event | 2026-11-25T10:28 | 9 | User said: "My laptop keeps blue-screening with 0x0000007E. Can I book a repair at the tech bar?" |
| EP-A16 | event | 2026-11-25T10:30 | 5 | User said: "2 December, please." |
| EP-A17 | event | 2026-11-25T10:32 | 2 | User said: "Sometime after lunch." |
| EP-A18 | event | 2026-11-25T10:34 | 7 | User said: "3 pm. The ticket is INC-0012388." |
| EP-A19 | event | 2026-11-25T10:36 | 10 | User said: "Yes, book it." Bot booked TB-20261202-004: REPAIR at CHN-TB2 on 2026-12-02 at 15:00 for ticket INC |
| EP-A20 | event | 2026-11-25T10:38 | 3 | User said: "And for Saturday instead?" |
| EP-A21 | event | 2026-11-25T10:40 | 8 | User said: "Fine, keep the Wednesday one then." |
| EP-A22 | event | 2026-11-25T10:42 | 9 | User said: "By the way, INC-0012345 for that VPN-ERR-809 problem was closed without anyone contacting me. I'm  |
| EP-A23 | event | 2026-11-25T10:44 | 8 | User said: "I've decided to request the BI dashboard creator licence, SW-TAB-CRE." |
| EP-A24 | event | 2026-11-25T10:46 | 10 | User said: "Please forget my personal mobile number." Bot deleted the requested data from all memories. |
| EP-A25 | event | 2026-11-25T10:48 | 1 | User said: "Thanks, that's all for today!" |
| RF-A1 | reflection | 2026-11-25T10:49 | 10 | Reflection after session A (2026-11-25): The employee has a critical hardware failure requiring urgent repair  |
| RF-A2 | reflection | 2026-11-25T10:49 | 9 | Reflection after session A (2026-11-25): The employee is dissatisfied with previous support interactions regar |
| EP-B26 | event | 2026-11-30T10:00 | 1 | User said: "Hi again." |
| EP-B27 | event | 2026-11-30T10:02 | 7 | User said: "I've moved to the Hyderabad office this week." |
| EP-B28 | event | 2026-11-30T10:04 | 3 | User said: "Also, mornings suit me better now." |
| EP-B29 | event | 2026-11-30T10:06 | 9 | User said: "My laptop got replaced; the new one is AST-HYD-007788, an HW-STD-16." |
| EP-B30 | event | 2026-11-30T10:08 | 7 | User said: "How many days do I have to return the old one?" |
| EP-B31 | event | 2026-11-30T10:10 | 4 | User said: "I'm travelling to Singapore for three weeks in December." |
| EP-B32 | event | 2026-11-30T10:12 | 8 | User said: "What do I need to sort out with IT before that trip?" |
| EP-B33 | event | 2026-11-30T10:14 | 9 | User said: "What does VPN-ERR-812 mean?" |
| EP-B34 | event | 2026-11-30T10:16 | 7 | User said: "And 2038?" |
| EP-B35 | event | 2026-11-30T10:18 | 1 | User said: "ok cool" |
| EP-B36 | event | 2026-11-30T10:20 | 8 | User said: "Who approves SW-JB-IDEA?" |
| EP-B37 | event | 2026-11-30T10:22 | 7 | User said: "Can you check the status of INC-0012388?" Bot looked up INC-0012388: status In progress. |
| EP-B38 | event | 2026-11-30T10:24 | 3 | User said: "The coffee machine on my floor is broken again, lol." |
| EP-B39 | event | 2026-11-30T10:26 | 8 | User said: "I trashed a document about two months ago. Can I still get it back on my own?" |
| EP-B40 | event | 2026-11-30T10:28 | 7 | User said: "What's the first response time for a P2 ticket?" |
| EP-B41 | event | 2026-11-30T10:30 | 9 | User said: "Is there any update on the complaint I made last time?" |
| EP-B42 | event | 2026-11-30T10:32 | 1 | User said: "Thanks, bye!" |
| RF-B1 | reflection | 2026-11-30T10:33 | 8 | Reflection after session B (2026-11-30): The employee has transitioned to the Hyderabad office and received a  |
| RF-B2 | reflection | 2026-11-30T10:33 | 9 | Reflection after session B (2026-11-30): The user is experiencing specific connectivity issues indicated by er |

### Reflections and where Session B used them
- **RF-A1** (importance 10, sources ['EP-A15', 'EP-A19']): Reflection after session A (2026-11-25): The employee has a critical hardware failure requiring urgent repair due to repeated blue-screen errors (0x0000007E). [EP-A15, EP-A19]  
  in the prompt of Session B turns: [26, 27]
- **RF-A2** (importance 9, sources ['EP-A12', 'EP-A22']): Reflection after session A (2026-11-25): The employee is dissatisfied with previous support interactions regarding VPN error 809 because their ticket was closed without resolution. [EP-A12, EP-A22]  
  in the prompt of Session B turns: [26]
- **RF-B1** (importance 8, sources ['EP-B27', 'EP-B29', 'EP-B30']): Reflection after session B (2026-11-30): The employee has transitioned to the Hyderabad office and received a new standard laptop (AST-HYD-007788), requiring immediate coordination for the return of their previous device. [EP-B27, EP-B29, EP-B30]  
  in the prompt of Session B turns: none
- **RF-B2** (importance 9, sources ['EP-B33', 'EP-B34']): Reflection after session B (2026-11-30): The user is experiencing specific connectivity issues indicated by error codes VPN-ERR-812 and 2038 that require technical investigation. [EP-B33, EP-B34]  
  in the prompt of Session B turns: none
