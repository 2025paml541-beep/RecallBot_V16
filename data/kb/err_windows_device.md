---
doc_id: KB-ERR-003
title: Windows update, BitLocker and device error codes
version: 2026
valid_from: 2026-01-01
valid_to:
status: current
---
# Windows update, BitLocker and device error codes

## 0x80070005: access denied during update or install
The installer lacks administrator rights. Standard users do not have local admin. Install approved software only from Company Portal, which installs with the right privileges. If Company Portal itself shows 0x80070005, restart the device and retry; if it repeats, raise an incident with category DEV-SW.

## 0x8024402C: update server unreachable
Windows Update cannot reach the internal update server, usually because the device has been off the corporate network or VPN for more than 30 days. Connect to the VPN for at least one hour so the device can sync, then select "Check for updates" again.

## 0x800F0922: update failed to install
Often caused by too little free space on the system drive. Updates need at least 20 GB free. Clear Downloads and Temp folders, then retry. A device that fails the same update three times is reimaged at the tech bar.

## BitLocker recovery screen
If the laptop asks for a 48-digit BitLocker recovery key at start-up, do not keep restarting. The key is stored against the asset tag. Call extension 4357 and give your employee ID and the 8-character Key ID shown on screen. The desk reads the key out after identity checks. This happens after firmware updates or when a docking station is changed.

## DEV-NC: device not compliant
Company Portal shows "not compliant" when encryption is off, the OS is more than two feature versions behind, antivirus is disabled, or the device has not checked in for 14 days. Non-compliant devices lose access to email and VPN (VPN-ERR-812) after a 72-hour grace period.

## Blue screen (stop code) errors
Note the stop code, for example CRITICAL_PROCESS_DIED or 0x0000007E, and take a photo of the screen. One blue screen is usually harmless. Two or more in a week: raise an incident with category DEV-HW and attach the photo. The tech bar can run hardware diagnostics in about 30 minutes.

## Slow device
Before raising a ticket, restart (not just close the lid), check that no updates are pending, and close browser tabs. Devices older than the refresh cycle in KB-POL-002 are prioritised for replacement rather than repair.
