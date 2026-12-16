# DigitalPersona SDK Integration Guide

This document provides a technical overview of how **DigitalPersona Bridge** integrates with the official HID Global / DigitalPersona U.are.U C SDK on Windows and Linux.

---

## 1. SDK Architecture Overview

The DigitalPersona U.are.U SDK consists of two primary runtime layers:

```
┌────────────────────────────────────────────────────────┐
│             DigitalPersona Bridge (Python)             │
└───────────────────────────┬────────────────────────────┘
                            │ (ctypes / cffi)
        ┌───────────────────┴───────────────────┐
        ▼                                       ▼
┌───────────────────────────┐       ┌───────────────────────────┐
│   Device Driver Library   │       │ Biometric Matching Engine │
│     libdpfpdd.so / .dll   │       │     libdpfj.so / .dll     │
├───────────────────────────┤       ├───────────────────────────┤
│ • dpfpdd_init()           │       │ • dpfj_create_fmd_from_raw│
│ • dpfpdd_query_devices()  │       │ • dpfj_start_enrollment() │
│ • dpfpdd_open()           │       │ • dpfj_add_to_enrollment()│
│ • dpfpdd_capture()        │       │ • dpfj_create_enrollment()│
│ • dpfpdd_get_device_status│       │ • dpfj_compare() [1:1]    │
│ • dpfpdd_close()          │       │ • dpfj_identify() [1:N]   │
└───────────────────────────┘       └───────────────────────────┘
```

---

## 2. Core SDK Library Specifications

| Platform | Device Driver Library | Biometric Matching Library | Standard Path |
|---|---|---|---|
| **Linux (x64)** | `libdpfpdd.so` | `libdpfj.so` | `/usr/lib/` or `/usr/local/lib/` |
| **Windows (x64)**| `dpfpdd.dll` | `dpfj.dll` | `C:\Windows\System32\` or `Program Files\...\x64\` |

---

## 3. Supported Fingerprint Hardware Models

1. **DigitalPersona U.are.U 4500 Reader:**
   - Optical sensor, blue flashing guide LED
   - Resolution: 500 DPI, 8-bit grayscale
   - Image Dimensions: ~290 × 384 pixels
   - USB PID / VID: `05ba:000a` or `08ff:0012`
2. **DigitalPersona U.are.U 5100 / 5160 / 5200 / 5300 Series:**
   - Optical FIPS 201 / PIV certified readers
   - FMD Format: ANSI 378-2004 or ISO 19794-2-2005
   - USB PID: `05ba:0010` / `05ba:0011` / `05ba:0013`

---

## 4. Multi-Sample Enrollment Workflow

According to official DigitalPersona engineering recommendations:
1. Four (4) distinct pre-registration feature sets (`DPFJ_FMD_DP_PRE_REG_FEATURES`) must be collected.
2. Each sample is fed sequentially into `dpfj_add_to_enrollment()`.
3. Once all 4 samples are registered, `dpfj_create_enrollment_fmd()` synthesizes the master `DPFJ_FMD_DP_REG_FEATURES` template.
4. The template is encrypted with AES-256-GCM and stored in SQLite.

---

## 5. False Match Rate (FAR) and Dissimilarity Scaling

In the DigitalPersona C API, match comparison results are expressed on a dissimilarity scale:
- `0`: Identical match
- `DPFJ_PROBABILITY_ONE` (`0x7FFFFFFF` or `2,147,483,647`): Maximum distance / total mismatch

### Threshold Mapping
To configure a False Match Rate (FAR) of **0.001% (1 in 100,000)**:
```python
threshold = int(2147483647 / 100000) # = 21474
```
A match is recognized when `dissimilarity_score < threshold`.
