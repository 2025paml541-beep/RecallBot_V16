---
doc_id: KB-POL-001
title: Password and MFA policy
version: 2026
valid_from: 2026-01-01
valid_to:
status: current
---
# Password and MFA policy (2026 edition)

This edition replaces the 2025 policy from 1 January 2026. It applies to every employee, contractor and intern with a corporate account.

## What changed from 2025
- Minimum length rises from 10 to 14 characters.
- Scheduled 90-day expiry is removed. Passwords now change only when a compromise is suspected, when the user asks, or when the security team forces a reset.
- SMS codes (MFA-S1) are retired as a second factor from 1 March 2026.
- Lockout is relaxed to 10 failed attempts with a 30-minute lock.

## Password rules
A corporate password must be at least 14 characters. Passphrases of four or more unrelated words are encouraged. Complexity symbols are no longer required, but the password is checked against a list of known breached passwords and is rejected if it appears there. The last 10 passwords cannot be reused. The approved password manager remains the company vault, SW-VLT-ENT.

## Account lockout
After 10 failed sign-in attempts the account is locked for 30 minutes. Three lockouts in one day raise an ACC-LOCK ticket automatically at priority P3.

## Multi-factor authentication
MFA is mandatory for every sign-in from outside the office network and for all admin consoles. Accepted second factors in 2026:
- the authenticator app with number matching (MFA-A2), which replaces MFA-A1, and
- FIDO2 hardware keys (MFA-H2) for staff without a company phone or who travel to restricted countries.
Users still on MFA-A1 are moved to MFA-A2 at their next sign-in.

## Resetting a password
Use reset.corp.example. Identity is now confirmed with the authenticator app (MFA-A2) instead of an SMS code. If the portal fails, call the service desk on extension 4357. The temporary password is valid for 8 hours (down from 24) and must be changed at first sign-in.

## Exceptions
Exceptions need written approval from Information Security and are reviewed every three months.
