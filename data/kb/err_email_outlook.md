---
doc_id: KB-ERR-002
title: Email and Outlook error codes
version: 2026
valid_from: 2026-01-01
valid_to:
status: current
---
# Email and Outlook error codes

Corporate mail runs on the hosted mail platform. The desktop client is Outlook (part of SW-OFF-365E3); webmail is at mail.corp.example.

## MBX-4012: mailbox full
Your mailbox has reached its 50 GB quota and can no longer send mail. Receiving continues until 55 GB, after which incoming mail bounces. Empty Deleted Items, then enable Online Archive (File > Tools > Mailbox cleanup). The archive gives a further 100 GB. Quota increases are not granted; archiving is the fix.

## MBX-4021: licence not assigned
The account has no mail licence, which usually happens to new joiners whose contract start date was changed, or to staff returning from long leave. The fix is done by the service desk: raise a request with category ACC-LIC and quote your employee ID. Typical turnaround is 4 business hours.

## MBX-5310: send-as permission denied
You tried to send from a shared mailbox you do not have Send-As rights on. The owner of the shared mailbox must approve the access in a REQ ticket. Send-on-behalf is granted by default; Send-As is not.

## OUT-0x800CCC0E: cannot connect to server
Outlook cannot reach the mail server. Check internet access and whether webmail works. If webmail works, the Outlook profile is damaged: close Outlook, open Control Panel > Mail > Show Profiles, add a new profile and set it as default.

## OUT-0x8004010F: data file cannot be accessed
The local cache file (.ost) is corrupt. Close Outlook, rename the .ost file in the local AppData Outlook folder, and restart Outlook to rebuild the cache. Rebuilding can take an hour for large mailboxes.

## Mail delivery delays
Mail from outside the company is scanned by the secure gateway and may be held for up to 15 minutes. Messages flagged as suspicious go to quarantine; you get a digest at 09:00 and 15:00 and can release legitimate mail from the digest. Never release mail you did not expect; report it instead (see KB-SEC-001).

## Distribution lists
Lists are requested with category MAIL-DL. A list needs two owners. Lists with no activity for 12 months are archived.
