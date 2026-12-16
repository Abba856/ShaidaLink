# DigitalPersona Hardware Testing Checklist

Use this validation checklist before certifying a physical DigitalPersona scanner for live production attendance deployment.

---

## 1. Physical Scanner Inspection

| # | Inspection Item | Pass / Fail | Notes |
|---|---|---|---|
| 1.1 | Verify physical reader model label (e.g. U.are.U 4500, 5160, 5300) | [ ] | |
| 1.2 | Verify glass platen is clean, free of scratches, moisture, or adhesive residue | [ ] | |
| 1.3 | USB cable has no cuts, kinks, or connector looseness | [ ] | |

---

## 2. Driver & System Verification

| # | Check Item | Windows Command / Step | Linux Command / Step | Pass / Fail |
|---|---|---|---|---|
| 2.1 | USB device detected | Device Manager -> Biometric Devices | `lsusb \| grep -i -E "05ba\|08ff"` | [ ] |
| 2.2 | SDK libraries installed | Verify `dpfpdd.dll` in System32 | Verify `ldconfig -p \| grep dpfpdd` | [ ] |
| 2.3 | USB Read/Write Permissions | Granted by Windows Driver | `ls -l /dev/bus/usb/...` (group plugdev) | [ ] |

---

## 3. Application Hardware Diagnostics

Launch `DigitalPersona Bridge` and open **Device Management**:

| # | Test Step | Expected Result | Pass / Fail |
|---|---|---|---|
| 3.1 | Click **Scan USB Bus** | Reader appears in table with accurate Model and Serial Number | [ ] |
| 3.2 | Click **Connect Scanner** | Sensor status transitions to "Connected / Ready" (Green Badge) | [ ] |
| 3.3 | Blue LED sensor illumination | Blue guide LED lights up steady on the scanner platen | [ ] |
| 3.4 | Click **Test Capture** | Prompt instructs to place finger; capture completes within timeout | [ ] |
| 3.5 | Optical Quality Assessment | Sample quality score is >= 70% for clean finger placement | [ ] |
| 3.6 | Disconnection resilience | Unplug USB cable while app is open; verify app handles disconnect gracefully without crashing | [ ] |
| 3.7 | Hotplug re-connection | Replug USB cable; click **Connect Scanner**; connection re-established | [ ] |

---

## 4. Biometric Workflow Certification

| # | Test Step | Expected Result | Pass / Fail |
|---|---|---|---|
| 4.1 | 4-Sample Enrollment | Collect 4 scans for student; template generated and saved | [ ] |
| 4.2 | AES-256-GCM verification | Inspect SQLite database; verify `encrypted_template` is ciphertext | [ ] |
| 4.3 | Duplicate Finger Detection | Attempt enrolling same finger to a different student; rejected with DuplicateFingerprintError | [ ] |
| 4.4 | 1:1 Verification Match | Scan enrolled student finger; match confidence > 90% | [ ] |
| 4.5 | 1:1 Verification Non-Match | Scan non-enrolled finger; rejected with Match Failed | [ ] |
| 4.6 | 1:N Rapid Identification | Scan student finger; correct student identified in < 200ms | [ ] |
| 4.7 | Offline Attendance Logging | Event recorded in local SQLite queue with unique UUID | [ ] |
