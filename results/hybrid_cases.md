## Q05 @ chunk_size 128

**Q:** What is MBX-4012?  
**Gold:** KB-ERR-002@2026 - "Your mailbox has reached its 50 GB quota and can no longer send mail."

**dense** (gold = KB-ERR-002@2026#128-00)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-SVC-004@2026#128-03 | 0.329 | Lost or stolen devices |  |
| 2 | KB-POL-001@2026#128-00 | 0.3095 | Password and MFA policy (2026 edition) |  |
| 3 | KB-POL-001@2026#128-03 | 0.3027 | Multi-factor authentication |  |
| 4 | KB-POL-001@2026#128-02 | 0.293 | Account lockout |  |
| 5 | KB-POL-002@2026#128-01 | 0.2872 | What changed from 2025 |  |

**bm25** (gold = KB-ERR-002@2026#128-00)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-ERR-002@2026#128-01 | 10.8951 | MBX-4012: mailbox full |  |
| 2 | KB-ERR-002@2026#128-00 | 10.2483 | Email and Outlook error codes | yes |
| 3 | KB-ERR-002@2026#128-02 | 2.703 | MBX-5310: send-as permission denied |  |
| 4 | KB-SVC-003@2026#128-02 | 2.6311 | Day one |  |

**hybrid** (gold = KB-ERR-002@2026#128-00)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-ERR-002@2026#128-00 | 0.0291 | Email and Outlook error codes | yes |
| 2 | KB-ERR-002@2026#128-01 | 0.0164 | MBX-4012: mailbox full |  |
| 3 | KB-SVC-004@2026#128-03 | 0.0164 | Lost or stolen devices |  |
| 4 | KB-POL-001@2026#128-00 | 0.0161 | Password and MFA policy (2026 edition) |  |
| 5 | KB-ERR-002@2026#128-02 | 0.0159 | MBX-5310: send-as permission denied |  |

## Q21 @ chunk_size 256

**Q:** I trashed a document a few weeks ago. Can I still get it back on my own?  
**Gold:** KB-SVC-006@2026 - "deleted files stay in the recycle bin for 93 days and can be restored by the user"

**dense** (gold = KB-SVC-006@2026#256-00)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-SVC-006@2026#256-00 | 0.3989 | Shared drives, cloud storage and file recovery | yes |
| 2 | KB-SVC-006@2026#256-01 | 0.351 | Recovering deleted files |  |
| 3 | KB-SVC-005@2026#256-00 | 0.23 | Printers, scanners and peripherals |  |
| 4 | KB-ERR-002@2026#256-00 | 0.2103 | Email and Outlook error codes |  |
| 5 | KB-SVC-001@2026#256-01 | 0.1835 | Licensed software (needs approval) |  |

**bm25** (gold = KB-SVC-006@2026#256-00)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-POL-001@2026#256-01 | 3.1899 | Account lockout |  |
| 2 | KB-SVC-004@2026#256-01 | 2.9796 | Working abroad |  |
| 3 | KB-SVC-005@2026#256-01 | 2.8585 | Printer error codes |  |
| 4 | KB-SLA-001@2026#256-01 | 2.7469 | Priorities |  |
| 5 | KB-SVC-002@2026#256-01 | 2.6437 | Slot types |  |

**hybrid** (gold = KB-SVC-006@2026#256-00)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-SVC-004@2026#256-01 | 0.0311 | Working abroad |  |
| 2 | KB-SLA-001@2026#256-01 | 0.0297 | Priorities |  |
| 3 | KB-SVC-005@2026#256-01 | 0.0289 | Printer error codes |  |
| 4 | KB-ERR-002@2026#256-01 | 0.0284 | MBX-5310: send-as permission denied |  |
| 5 | KB-SVC-003@2026#256-01 | 0.0277 | Day one |  |

## Q07 @ chunk_size 128

**Q:** What should I do about OUT-0x800CCC0E?  
**Gold:** KB-ERR-002@2026 - "the Outlook profile is damaged"

**dense** (gold = KB-ERR-002@2026#128-02)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-ERR-003@2026#128-03 | 0.4112 | DEV-NC: device not compliant |  |
| 2 | KB-ERR-003@2026#128-04 | 0.3675 | Blue screen (stop code) errors |  |
| 3 | KB-ERR-003@2026#128-01 | 0.3223 | 0x8024402C: update server unreachable |  |
| 4 | KB-SVC-005@2026#128-02 | 0.3173 | Printer error codes |  |
| 5 | KB-ERR-003@2026#128-00 | 0.3039 | Windows update, BitLocker and device error codes |  |

**bm25** (gold = KB-ERR-002@2026#128-02)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-ERR-002@2026#128-02 | 10.6066 | MBX-5310: send-as permission denied | yes |
| 2 | KB-ERR-003@2026#128-04 | 2.652 | Blue screen (stop code) errors |  |
| 3 | KB-FAQ-001@2026#128-03 | 2.5193 | How do I give feedback or complain about a ticket? |  |
| 4 | KB-SLA-001@2026#128-03 | 2.3032 | Escalation |  |
| 5 | KB-FAQ-001@2026#128-02 | 2.2268 | Can IT install software on my personal laptop? |  |

**hybrid** (gold = KB-ERR-002@2026#128-02)

| rank | chunk | score | section | gold |
|---|---|---|---|---|
| 1 | KB-ERR-003@2026#128-04 | 0.0323 | Blue screen (stop code) errors |  |
| 2 | KB-ERR-003@2026#128-03 | 0.0313 | DEV-NC: device not compliant |  |
| 3 | KB-ERR-002@2026#128-03 | 0.0303 | OUT-0x8004010F: data file cannot be accessed |  |
| 4 | KB-ERR-003@2026#128-02 | 0.0269 | BitLocker recovery screen |  |
| 5 | KB-ERR-001@2026#128-00 | 0.0267 | VPN error codes and fixes |  |

