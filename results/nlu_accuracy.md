# NLU accuracy (rules + regex), 30 held-out utterances

- Intent accuracy: **28/30 = 93%**
- Entity accuracy (labelled entities): **14/14 = 100%**

| id | utterance | gold intent | predicted | intent | entity misses |
|---|---|---|---|---|---|
| N01 | Hello there | greeting | greeting | ok |  |
| N02 | What does MBX-5310 mean? | kb_question | kb_question | ok |  |
| N03 | How do I get colour printing turned on? | kb_question | kb_question | ok |  |
| N04 | I need to book a handover slot for my new laptop | book_slot | book_slot | ok |  |
| N05 | Bengaluru, next Monday | provide_slot | provide_slot | ok |  |
| N06 | 10:30 works | provide_slot | provide_slot | ok |  |
| N07 | Maybe in the evening | provide_slot | provide_slot | ok |  |
| N08 | yes please do | confirm_yes | confirm_yes | ok |  |
| N09 | No, change the time | confirm_no | confirm_no | ok |  |
| N10 | What's the status of REQ-0045678? | ticket_status | ticket_status | ok |  |
| N11 | Please delete my home address | forget | forget | ok |  |
| N12 | I'm really frustrated, nobody answered my ticket | complaint | inform | WRONG |  |
| N13 | And 720? | followup | followup | ok |  |
| N14 | My manager is Meera Iyer | inform | inform | ok |  |
| N15 | Which floor did I say I sit on? | recall_question | recall_question | ok |  |
| N16 | thanks a lot, bye | thanks_bye | thanks_bye | ok |  |
| N17 | Where do I collect a parking pass? | out_of_scope | out_of_scope | ok |  |
| N18 | Can I install Python without approval? | kb_question | kb_question | ok |  |
| N19 | My printer shows PRN-E40, what now? | kb_question | kb_question | ok |  |
| N20 | I work in the finance team | inform | inform | ok |  |
| N21 | ok | smalltalk | smalltalk | ok |  |
| N22 | Could you reserve a tech bar visit at Hyderabad on 4 December? | book_slot | book_slot | ok |  |
| N23 | What's my employee ID again? | recall_question | recall_question | ok |  |
| N24 | How long is the response time for a P1 incident? | kb_question | kb_question | ok |  |
| N25 | My VPN keeps saying 809 when I'm at the airport | kb_question | inform | WRONG |  |
| N26 | Is BLR-TB1 open on Saturdays? | kb_question | kb_question | ok |  |
| N27 | the ticket is INC-0012345 | provide_slot | provide_slot | ok |  |
| N28 | Forget that I'm travelling next month | forget | forget | ok |  |
| N29 | I've decided to switch to the FIDO2 key | inform | inform | ok |  |
| N30 | great, cheers | thanks_bye | thanks_bye | ok |  |
