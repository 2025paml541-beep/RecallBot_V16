---
doc_id: KB-SVC-007
title: Office Wi-Fi and network access
version: 2026
valid_from: 2026-01-01
valid_to:
status: current
---
# Office Wi-Fi and network access

## Networks
| SSID | Who | How to join |
|---|---|---|
| CORP-SECURE | Enrolled corporate laptops and phones | Automatic, using the device certificate |
| CORP-BYOD | Personal phones enrolled with MDM-BYOD | Automatic after enrolment |
| CORP-GUEST | Visitors | Voucher valid for 24 hours |

CORP-SECURE gives full internal access without VPN. CORP-BYOD gives internet, mail and chat only. CORP-GUEST is internet only and is isolated from the corporate network.

## Guest vouchers
Reception issues guest vouchers on request from the host employee. A voucher is valid for 24 hours and for up to 3 devices. Contractors working on site for more than 5 days need a contractor account instead of daily vouchers.

## Wi-Fi error codes
- NET-W01: certificate missing. The device was not enrolled or its certificate expired. Open Company Portal and select "Sync"; if it repeats, book a QUICK slot at the tech bar.
- NET-W05: authentication timeout. Usually busy access points in meeting rooms; move closer to the corridor or use a wired port.
- NET-W09: IP address not assigned. Turn Wi-Fi off and on, then forget and rejoin the network. If several people see NET-W09 in the same area, raise one incident with category NET-WIFI and the floor and room number; the desk links the reports.

## Wired network
Desk ports are blue. A port that does not work should be reported with the port label (format P-<floor>-<number>). Grey ports are reserved for phones and printers.

## Network performance
Video calls need at least 2 Mbps. Large downloads above 10 GB should run outside 10:00-17:00 to avoid slowing the site network.
