# RecallBot V16 architecture (Task 2a)

Labels are the real function and file names in `src/`. Long-term memory (Task 3) is on in `hybrid_sem` (semantic) and `hybrid_mem` (semantic + episodic).

```mermaid
flowchart LR
    U([User turn]) --> NLU["nlu.parse()<br/>rules: intent()<br/>regex: entities()"]
    NLU --> ST["state.DialogueState.update()<br/>state tracker"]
    ST --> DM{"dm.RecallBot.handle()<br/>dialogue manager"}

    DM -->|book_slot / provide_slot| BK["do_booking()<br/>slot filling + clarify"]
    BK --> GT[("db.get_ticket()<br/>DB read")]
    BK --> VB["db.validate_booking()"]
    DM -->|confirm_yes only| BS[("db.book_slot()<br/>DB WRITE")]
    DM -->|kb_question / followup| KB["kb_answer()"]
    KB --> SK["retriever.search_kb()<br/>dense + own BM25 -> own RRF"]
    SK --> IDX[("index/kb_128.npy<br/>+ metadata")]
    DM -->|recall_question| RC["do_recall()"]
    DM -->|forget| FG["do_forget()<br/>redact history + summary"]
    DM -->|greeting / inform / complaint ...| OP["do_open()"]

    subgraph STM["Short-term memory (model-native, in the prompt)"]
      W["window(): full / trim k=6 / summary + last 2"]
      SUM["fold_summary()<br/>call_type=summary"]
    end
    subgraph PROC["Procedural memory (external files)"]
      SP["skills/system_prompt.v1.md"]
      TS["skills/book_slot_steps.v1.md"]
    end
    subgraph LTM["Long-term memory (external, memory/&lt;run&gt;_&lt;config&gt;/)"]
      SEM[("semantic.json + vectors<br/>extract_facts() / add_fact()<br/>supersede by key")]
      EPI[("episodes.json + vectors<br/>add_episode() + rate_importance()<br/>score(): recency+importance+relevance")]
      REF["reflect()<br/>end of session"]
    end
    DM -->|after every reply| WM["write_memory()"]
    WM --> SEM
    WM --> EPI
    REF --> EPI
    FG --> FGL["LongTermMemory.forget()<br/>delete records, vectors, episodes"]
    FGL --> SEM
    FGL --> EPI
    BK -->|location slot| SEM

    PROC -->|"load_skill()"| PB["build_prompt()<br/>token budget 4096 - 300"]
    STM --> PB
    KB --> PB
    RC --> PB
    OP --> PB
    SEM -->|"search_semantic() top 5"| PB
    EPI -->|"search_episodes() top 3"| PB
    PB --> LLM["llm.chat()<br/>qwen3.5:9b-mlx via Ollama"]
    BK --> TPL["template NLG"]
    BS --> TPL
    FG --> TPL
    LLM --> R([Reply])
    TPL --> R
    LLM & SK & GT & BS --> LOG[["call_logger.log_call()<br/>logs/calls.jsonl"]]
```

## NLG split
- **Template NLG**: slot questions, clarification, confirmation summary, booking result, ticket status, forget, out-of-scope. These must be exact (the write depends on them).
- **LLM NLG**: knowledge-base answers (with citations), recall answers, open turns.

## Decoding
- Task turns (KB, recall, summary): temperature 0, top_p 1 (greedy) so answers stay grounded and the three strategies are comparable.
- Memory calls (extract, importance, reflect): temperature 0, so the stored memory is reproducible.
- Open turns: temperature 0.7, top_p 0.9 for natural small talk; there is no single right answer.
- All calls: `num_ctx` 4096 (variant window), reply cap 300 tokens (120 for open turns), seed 7.
