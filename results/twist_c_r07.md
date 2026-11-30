# Task 3(f) twist C: codes and IDs (run r07)

## How dense and BM25 see a code

| code | MiniLM WordPiece pieces | our BM25 tokens | BM25 df / IDF (N=70 chunks) |
|---|---|---|---|
| MBX-4012 | mb ##x - 401 ##2 | mbx-4012 mbx 4012 | 2 / 3.35 (`mbx-4012`) |
| MBX-4021 | mb ##x - 402 ##1 | mbx-4021 mbx 4021 | 3 / 3.01 (`mbx-4021`) |
| VPN-ERR-2038 | vp ##n - er ##r - 203 ##8 | vpn-err-2038 vpn err 2038 | 2 / 3.35 (`vpn-err-2038`) |
| VPN-ERR-720 | vp ##n - er ##r - 720 | vpn-err-720 vpn err 720 | 2 / 3.35 (`vpn-err-720`) |
| VPN-ERR-809 | vp ##n - er ##r - 80 ##9 | vpn-err-809 vpn err 809 | 2 / 3.35 (`vpn-err-809`) |
| VPN-ERR-812 | vp ##n - er ##r - 81 ##2 | vpn-err-812 vpn err 812 | 5 / 2.56 (`vpn-err-812`) |
| VPN-ERR-999 | vp ##n - er ##r - 999 | vpn-err-999 vpn err 999 | 0 / 4.96 (`vpn-err-999`) |

## Near-identical codes look almost the same to the embedder

| query A | query B | cosine |
|---|---|---|
| What does MBX-4012 mean? | What does MBX-4021 mean? | 0.783 |
| What does VPN-ERR-809 mean? | What does VPN-ERR-812 mean? | 0.898 |
| What does VPN-ERR-720 mean? | What does VPN-ERR-2038 mean? | 0.866 |
| What does VPN-ERR-809 mean? | What does VPN-ERR-999 mean? | 0.868 |

## Hit rate on code vs other questions (from results/hit_rate_summary.md, Task 3b)

### code (n=16)

| chunk_size | method | @1 | @3 | @5 |
|---|---|---|---|---|
| 128 | dense | 0.19 | 0.62 | 0.81 |
| 128 | bm25 | 0.50 | 1.00 | 1.00 |
| 128 | hybrid | 0.38 | 0.94 | 0.94 |
| 256 | dense | 0.31 | 0.81 | 0.81 |
| 256 | bm25 | 0.62 | 1.00 | 1.00 |
| 256 | hybrid | 0.56 | 1.00 | 1.00 |
### no_code (n=14)

| chunk_size | method | @1 | @3 | @5 |
|---|---|---|---|---|
| 128 | dense | 0.57 | 0.93 | 0.93 |
| 128 | bm25 | 0.64 | 0.71 | 0.71 |
| 128 | hybrid | 0.64 | 0.71 | 0.93 |
| 256 | dense | 0.57 | 0.93 | 0.93 |
| 256 | bm25 | 0.64 | 0.71 | 0.71 |
| 256 | hybrid | 0.57 | 0.71 | 0.71 |
### paraphrase (n=6)

| chunk_size | method | @1 | @3 | @5 |
|---|---|---|---|---|
| 128 | dense | 0.33 | 0.83 | 0.83 |
| 128 | bm25 | 0.33 | 0.33 | 0.33 |
| 128 | hybrid | 0.33 | 0.33 | 0.83 |
| 256 | dense | 0.50 | 0.83 | 0.83 |
| 256 | bm25 | 0.17 | 0.33 | 0.33 |
| 256 | hybrid | 0.17 | 0.33 | 0.33 |

## Twist probes on hybrid_mem (run r07, Session B, auto check only; manual judging pending)

| probe | question | retrieved chunks | answer | auto |
|---|---|---|---|---|
| C1 | What's the difference between MBX-4012 and MBX-4021? | KB-POL-002@2026#128-02, KB-FAQ-001@2026#128-02, KB-ERR-002@2026#128-01 | MBX-4012 means your mailbox is full, requiring archiving to free up space, while MBX-4021 means your account has no mail licence assigned, which usually happens to new joiners or staff returning from leave.  [KB-ERR-002@2026#128-01] | 1 |
| C2 | What do I do about VPN-ERR-720? | KB-ERR-001@2026#128-00, KB-ERR-001@2026#128-01, KB-ERR-001@2026#128-04 | 1. Run the "Repair network" option in your GlobalConnect client settings. 2. Restart your computer. 3. If the error persists, raise an incident with category NET-VPN and attach the client logs (Help > Export logs).  [KB-ERR-001@2026#128-01] | 1 |
| C3 | Is VPN-ERR-999 something I can fix myself? | KB-ERR-001@2026#128-04, KB-ERR-001@2026#128-02, KB-ERR-001@2026#128-00 | I couldn't find that in the IT knowledge base or in what you've told me. I can raise a ticket for the service desk if you'd like. | 1 |
