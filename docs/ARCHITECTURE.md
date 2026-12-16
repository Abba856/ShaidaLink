# DigitalPersona Bridge - System Architecture

This document describes the software architecture, design patterns, security controls, and hardware abstraction of **DigitalPersona Bridge**.

---

## 1. Architectural Diagram

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Desktop GUI (PySide6)                           │
│  Dashboard │ Device Mgr │ Enrollment │ Verification │ Identification   │
│  Biometrics │ Sync Mgr │ Activity Logs │ Settings │ About             │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Qt Signals & Slots
┌───────────────────────────────────▼────────────────────────────────────┐
│                         Application Services                           │
│  DeviceService │ CaptureService │ EnrollmentService                   │
│  VerificationService │ IdentificationService │ SyncService             │
└─────────┬─────────────────────────┬────────────────────────────┬───────┘
          │                         │                            │
┌─────────▼───────────────┐ ┌───────▼─────────────────┐ ┌────────▼───────┐
│  Hardware Abstraction   │ │   Security & Database   │ │ Remote REST API│
│  Base FingerprintDevice │ │   AES-256-GCM Crypto    │ │ Attendance API │
│  ├── Windows Adapter    │ │   SQLite with WAL Mode  │ │ Client (HTTPX) │
│  ├── Linux Adapter      │ │   DAOs / Repositories   │ │ Offline Queue  │
│  └── Mock Adapter       │ │   Audit Logging         │ │ Retries / Back │
└─────────┬───────────────┘ └─────────────────────────┘ └────────────────┘
          │ (ctypes / cffi)
┌─────────▼───────────────┐
│  Native SDK Binaries    │
│  Linux: libdpfpdd/libdpfj
│  Windows: dpfpdd/dpfj   │
└─────────────────────────┘
```

---

## 2. Abstraction Layer Design

The system implements the **Adapter Pattern** through `FingerprintDevice`:
- High-level business logic (enrollment, attendance identification, student registries) never directly calls operating-system specific or vendor-specific C functions.
- `WindowsDigitalPersonaAdapter` and `LinuxDigitalPersonaAdapter` translate Python calls into ctypes invocations of the native C libraries.
- `MockDigitalPersonaAdapter` enables automated testing and UI development without hardware.
- The `DeviceManager` acts as a factory and facade, dynamically inspecting the operating system, testing for native shared objects, and falling back to the mock adapter if libraries are not detected.

---

## 3. Cryptography & Biometric Privacy

- **Encryption Algorithm:** AES-256-GCM (Authenticated Encryption with Associated Data).
- **Key Management:** Derived 256-bit symmetric key stored in protected filesystem location (`.master.key` with `0600` permissions) or provided via `ENCRYPTION_KEY_ENV`.
- **Integrity Validation:** Every biometric record binds student ID and finger position into the GCM Associated Authenticated Data (AAD). If a template is copied or moved to another student, decryption fails.
- **Privacy Enforcement:** Raw biometric pixel matrices and minutiae templates are scrubbed from log files via `SensitiveDataFilter`.

---

## 4. Offline Attendance Queue & Resilience

1. When student scans finger in 1:N attendance mode, the identification engine matches against local decrypted templates in memory.
2. An attendance event is generated with a unique UUID v4 and saved to SQLite `attendance_queue` with status `PENDING`.
3. If the server is offline, records remain safe in the local persistent database.
4. When connectivity returns, `SynchronizationService` flushes records in atomic batches to `POST /attendance/batch`.
5. Upon confirmation from the remote server, records are updated to `SYNCED`.
