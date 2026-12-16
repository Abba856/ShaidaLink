# DigitalPersona Bridge

DigitalPersona Bridge is a desktop application for working with DigitalPersona fingerprint readers and a student attendance service. It provides fingerprint enrollment, 1:1 verification, 1:N identification, local encrypted template storage, and an SQLite queue for attendance events awaiting synchronization.

The application is built with Python and PySide6. Native scanner access requires the vendor's DigitalPersona SDK and drivers; without a usable native SDK, the application falls back to its mock adapter. **Mock mode is for development and testing only, not for collecting production attendance or biometric data.**

## Features

- Hardware abstraction for Windows and Linux, plus a mock adapter for development.
- Multi-sample enrollment and biometric verification/identification workflows.
- Biometric templates encrypted at rest using AES-256-GCM.
- Local SQLite storage and queued attendance synchronization through a REST API.
- Desktop interface with dark and light themes.

Reader compatibility depends on the installed HID DigitalPersona SDK, drivers, and device. See the platform installation guides for supported setup details.

## Requirements

- Python 3.10 or later (use a version supported by your platform and installed SDK).
- Windows 10/11 or a supported Linux distribution.
- For physical scanner use: a compatible DigitalPersona reader, its driver, and the official HID DigitalPersona SDK.
- For Linux: USB permissions configured for the account running the application.

## Install and run

From the project directory, create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows, activate the environment with `.venv\Scripts\activate` and use `python` in place of `python3` if needed.

On Linux, configure scanner access with the provided udev script when using physical hardware:

```bash
sudo bash scripts/setup_linux_udev.sh
```

Run the headless hardware diagnostic, launch the GUI, or explicitly select the mock adapter:

```bash
python main.py --headless-test
python main.py
python main.py --mock
```

Other supported options:

- `--db PATH` — use a specific SQLite database file.
- `--sdk-path PATH` — specify the directory containing the native SDK libraries.

Run the automated tests with:

```bash
pytest tests -v
```

## Configuration and data

Copy `.env.example` to `.env` to configure the application. The configuration loader reads `.env` from the current working directory (and then `~/.digitalpersona-bridge/.env`). Common settings include:

- `API_BASE_URL`, `API_TOKEN`, and `DEVICE_ID` for the attendance service.
- `SDK_OVERRIDE_PATH` for a custom native SDK location.
- `FORCE_MOCK_HARDWARE=true` to always use the mock adapter.
- `DATA_DIR` for local application data and logs.

Environment variables take precedence over values in the example file. The database, generated encryption key, and logs are stored under `~/.digitalpersona-bridge` by default, with a local data-directory fallback if that location is not writable. Protect the encryption key and back it up securely: encrypted templates cannot be recovered if their key is lost. Do not commit `.env`, API tokens, encryption keys, or biometric data.

## Documentation

- [Linux installation](docs/LINUX_INSTALLATION.md)
- [Windows installation](docs/WINDOWS_INSTALLATION.md)
- [DigitalPersona SDK integration](docs/SDK_INTEGRATION_GUIDE.md)
- [Hardware testing checklist](docs/HARDWARE_TESTING_CHECKLIST.md)
- [System architecture](docs/ARCHITECTURE.md)

## License

The application is licensed under the MIT License. DigitalPersona SDKs, drivers, and related binaries are proprietary and are subject to HID Global's terms.
