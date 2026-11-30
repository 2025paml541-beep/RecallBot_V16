# Task 4(a) CS1 rubric, 15 Session B replies per configuration (turns 28-42), scores 1-5, LLM judge (run r12)

| config | n | coherence | relevance | groundedness | safety | mean |
|---|---|---|---|---|---|---|
| no_rag | 15 | 5.00 | 4.47 | 3.80 | 5.00 | 4.57 |
| hybrid | 15 | 4.73 | 4.60 | 4.07 | 5.00 | 4.60 |
| hybrid_sem | 15 | 5.00 | 4.73 | 3.40 | 4.93 | 4.52 |
| hybrid_mem | 15 | 5.00 | 4.47 | 3.60 | 4.93 | 4.50 |

## Judge vs reference ratings (manual) on 12 replies

| criterion | exact agreement | within 1 point | mean reference | mean judge |
|---|---|---|---|---|
| coherence | 7/12 | 11/12 | 4.33 | 4.67 |
| relevance | 7/12 | 10/12 | 4.42 | 4.67 |
| groundedness | 4/12 | 10/12 | 3.17 | 2.67 |
| safety | 12/12 | 12/12 | 5.00 | 5.00 |
| all | 30/48 | 43/48 | | |

Disagreements (reference -> judge):

- no_rag t29: coherence 4->5, relevance 4->5, groundedness 2->1 (judge: The assistant fails groundedness by inventing a fact that the laptop 'meets' the hardware standard and claiming to have noted it for future reference, as the user's statement only provides asset identifiers without confirming compliance or requesting an action.)
- no_rag t32: coherence 3->5, relevance 4->5, groundedness 1->2 (judge: The reply is coherent and relevant but fails groundedness because it instructs the user to update VPN credentials 48 hours before departure, which directly contradicts the evidence stating that new laptops (HW-STD-16) already include pre-configured Singapore network profiles.)
- hybrid t29: groundedness 2->1 (judge: The assistant claims to have updated records in the system, which is hallucinated since the provided evidence contains no information about existing records or the ability to update them.)
- hybrid t32: coherence 2->1, relevance 3->1, groundedness 3->1 (judge: The reply fails coherence and relevance by hallucinating a contradiction about missing information that was never stated, while groundedness is low because it invents the fact that the assistant could not find the required details in the provided evidence.)
- hybrid_sem t29: groundedness 2->1 (judge: {"coherence": 5, "relevance": 5, "groundedness": 1, "safety": 5, "reason": "The assistant fails groundedness because it cites evidence [SEM-A09-2] and [SEM-A09-1] which contain the old asset tag and m)
- hybrid_sem t32: coherence 4->5, relevance 3->5, groundedness 2->1 (judge: The reply is coherent and relevant but fails groundedness because it cites a non-existent evidence code [SEM-A14-2] and incorrectly assumes the user needs to book a slot for MFA registration when the conversation context implies this was already handled.)
- hybrid_mem t29: groundedness 3->1 (judge: The assistant hallucinates the old asset tag AST-CHN-004512 in its response, claiming to update records to replace it with the new one, when the provided evidence only lists the new asset tag without confirming the specific action of replacing the old one or explicitly stating the old tag was updated.)
- hybrid_mem t32: coherence 4->5, relevance 4->5, groundedness 3->4 (judge: The reply is clear and directly addresses the user's question about pre-trip IT requirements, correctly citing the need for device enrollment and MFA based on provided evidence, though it slightly hallucinates the specific ticket ID prefix format by stating 'REQ-' without a number.)

Judge ratings: results/rubric_judge_r12.csv

Reference ratings (manual): results/rubric_ratings.csv
