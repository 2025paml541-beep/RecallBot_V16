---
doc_id: KB-ERR-001
title: VPN error codes and fixes
version: 2026
valid_from: 2026-01-01
valid_to:
status: current
---
# VPN error codes and fixes

The corporate VPN client is GlobalConnect (catalogue code SW-VPN-GC). Most connection problems show a numbered code in the client window. Look up the code below before raising a ticket.

## VPN-ERR-691: authentication failed
The username or password was rejected. Check Caps Lock, confirm the password works on reset.corp.example, and make sure the account is not locked (see KB-POL-001). If you recently changed your password, sign out of the client fully and sign in again so the cached credential is replaced.

## VPN-ERR-720: no protocol negotiated
Usually caused by a damaged network adapter driver after an operating-system update. Run the "Repair network" option in the client settings, then restart. If it persists, raise an incident with category NET-VPN and attach the client log (Help > Export logs).

## VPN-ERR-809: connection blocked by the network
The network you are on (often hotel, airport or home router with strict firewall) blocks the VPN ports. Switch the client to "TLS 443 mode" under Settings > Advanced, which tunnels over the normal web port. If you are on a customer site, ask the customer IT team to allow UDP 4500 and 500.

## VPN-ERR-812: policy denies access
Your account is not in the VPN access group, or the device is not compliant. New joiners get VPN access only after their device is enrolled in device management (see KB-SVC-004). Compliance failures are usually an expired antivirus definition or a pending reboot for updates.

## VPN-ERR-868: server name not resolved
The client cannot find the VPN gateway. Check general internet access first. If websites load, the local DNS may be filtering; switch to the backup gateway vpn2.corp.example in the server list.

## VPN-ERR-2038: MFA timeout
The MFA push (MFA-A2) was not approved within 60 seconds. Open the authenticator app before connecting, and check the phone has a data connection. Three timeouts in a row lock VPN sign-in for 10 minutes.

## When to raise a ticket
If the fix above does not work, raise an incident with category NET-VPN at priority P3. If you are fully unable to work remotely and have no office access, the desk may upgrade it to P2.
