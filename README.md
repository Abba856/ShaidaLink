# DigitalPersona Bridge

[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-blue.svg)](https://github.com)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.15-green.svg)](https://python.org)
[![GUI](https://img.shields.io/badge/GUI-PySide6%20(Qt%206)-orange.svg)](https://qt.io)
[![Encryption](https://img.shields.io/badge/Security-AES--256--GCM-red.svg)](https://cryptography.io)
[![Tests](https://img.shields.io/badge/Tests-16%20Passed-brightgreen.svg)](https://pytest.org)

**DigitalPersona Bridge** is an enterprise cross-platform desktop application designed to communicate directly with DigitalPersona optical fingerprint scanners (U.are.U 4500 and 5000 Series), capture biometric minutiae, securely manage encrypted student fingerprint templates, and synchronize attendance events with centralized University Student Attendance and Management Systems (SAMS).

---

## Key Features

- **Hardware Integration:** Communicates with DigitalPersona readers using the official HID DigitalPersona C SDK (`libdpfpdd.so` / `dpfpdd.dll` and `libdpfj.so` / `dpfj.dll`).
- **Supported Models:** DigitalPersona U.are.U 4500, 5100, 5160, 5200, and 5300.
- **Cross-Platform:** Seamless operation on both **Linux** (Ubuntu, Fedora, Debian, RHEL) and **Windows** (10, 11).
- **High-Fidelity Mock Adapter:** Built-in development simulator with realistic ridge generation, minutiae synthesis, quality metrics, and test hooks.
- **Biometric Security:** Biometric templates encrypted at rest with **AES-256-GCM** authenticated encryption with student-binding AAD.
- **4-Sample Progressive Enrollment:** Full multi-sample enrollment compliant with DigitalPersona SDK requirements.
- **1:1 Verification & 1:N Identification:** Rapid biometric comparison and one-to-many attendance identification.
- **Offline-First Resilience:** Local SQLite attendance buffer that queues events when offline and flushes with exponential backoff upon reconnection.
- **Modern Enterprise GUI:** Polished PySide6 interface with responsive dark and light themes, metrics cards, and optical sensor animations.

---

## Directory Structure

```
digitalpersona-bridge/
├── main.py                     # Standalone desktop application entry point
├── requirements.txt            # Python dependencies
├── pyproject.toml              # Pytest configuration
├── .env.example                # Example environment variables
├── README.md                   # Application documentation
├── app/
│   ├── core/                   # Configuration, exceptions, sanitized logging
│   ├── hardware/               # Device abstraction, Windows/Linux/Mock adapters
│   ├── security/               # AES-256-GCM encryption & key management
│   ├── database/               # SQLite schema, migrations, and DAOs
│   ├── api/                    # REST API client & Pydantic models
│   ├── services/               # Biometrics, capture, enrollment, sync services
│   └── gui/                    # PySide6 main window, components, views, themes
├── native/
│   ├── linux/                  # C helper wrapper for libdpfpdd.so / libdpfj.so
│   └── windows/                # C helper wrapper for dpfpdd.dll / dpfj.dll
├── packaging/                  # PyInstaller build specs for Windows & Linux
├── scripts/                    # Udev setup and run scripts
├── tests/                      # 16 automated tests (database, crypto, biometrics, GUI)
└── docs/                       # Detailed installation & SDK documentation
```

---

## Quick Start Guide

### 1. Environment Setup

```bash
# Clone repository
cd digitalpersona-bridge

# Create Python virtual environment
python3 -m venv .venv
source .venv/bin/activate       # On Windows: .venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure USB Permissions (Linux only)

If running on Linux, grant access to USB scanner devices without requiring root:
```bash
sudo bash scripts/setup_linux_udev.sh
```

### 3. Run Self-Test Diagnostics (Headless)

```bash
python main.py --headless-test
```

### 4. Run Automated Test Suite

```bash
pytest tests -v
```

### 5. Launch the Desktop Application

```bash
python main.py
```

To run explicitly in development mock mode (without physical hardware connected):
```bash
python main.py --mock
```

---

## Documentation

- [Windows Installation Guide](docs/WINDOWS_INSTALLATION.md)
- [Linux Installation Guide](docs/LINUX_INSTALLATION.md)
- [DigitalPersona SDK Integration Guide](docs/SDK_INTEGRATION_GUIDE.md)
- [Hardware Testing Checklist](docs/HARDWARE_TESTING_CHECKLIST.md)
- [System Architecture](docs/ARCHITECTURE.md)

---

## License

Licensed under the MIT License. Official DigitalPersona SDK binaries are proprietary to HID Global.
