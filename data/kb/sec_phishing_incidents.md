---
doc_id: KB-SEC-001
title: Phishing, security incidents and privileged access
version: 2026
valid_from: 2026-01-01
valid_to:
status: current
---
# Phishing, security incidents and privileged access

## Reporting a suspicious email
Use the "Report phish" button in Outlook or webmail. It sends the message to the security team and removes it from your inbox. Do not forward suspicious mail to colleagues, and do not click links or open attachments to "check". You receive an automatic reply within 1 hour, with case ID format SEC-IR-NNNNN.

## If you clicked a link or entered your password
Act immediately:
1. Disconnect from Wi-Fi or unplug the network cable.
2. Call the security hotline on extension 7000 (24x7).
3. Change your password from a different, trusted device.
The case is handled as priority P1 under KB-SLA-001. Reporting quickly is never punished; delays cause most of the damage.

## Other security incidents
Report lost devices, unexpected MFA prompts you did not start, ransomware messages, or data sent to the wrong person on extension 7000. An unexpected MFA push should always be denied and reported; it usually means your password is known to someone else.

## Privileged and service accounts
Admin accounts use the prefix adm- and are separate from your daily account. They require a FIDO2 key (MFA-H2) and are checked out from the privileged access vault for a maximum of 8 hours. Service accounts have passwords of at least 30 characters rotated every 180 days by the vault; humans must not know them.

## Security awareness
Course SEC-AW-101 is mandatory within 7 days of joining and every 12 months after that. Overdue completion for more than 30 days suspends VPN access until done. Simulated phishing tests are sent monthly.

## Data classification
Data is labelled Public, Internal, Confidential or Restricted. Restricted data (customer personal data, payroll) must never leave approved systems or be sent to personal email.
