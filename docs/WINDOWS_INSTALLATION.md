# Windows Installation Guide: DigitalPersona Bridge

This guide details the end-to-end setup and deployment of **DigitalPersona Bridge** on Microsoft Windows 10 and Windows 11 (64-bit).

---

## 1. Prerequisites

- **Operating System:** Windows 10 (64-bit) or Windows 11 (64-bit)
- **Python:** Python 3.10 to 3.15 (64-bit)
- **Hardware:** DigitalPersona U.are.U 4500, 5100, 5200, or 5300 optical fingerprint reader
- **Privileges:** Administrator access for driver installation

---

## 2. DigitalPersona Driver & SDK Installation

To enable physical communication with DigitalPersona readers:

1. Download the official **HID Global DigitalPersona U.are.U SDK for Windows** (v2.2.3, v3.x, or latest).
2. Run the installer `setup.exe` as Administrator.
3. Select **Complete Installation** to install:
   - Device Drivers for U.are.U 4500 and 5000 series
   - C/C++ Native SDK Libraries (`dpfpdd.dll` and `dpfj.dll`)
4. Verify that the following files exist in your system path:
   ```cmd
   C:\Windows\System32\dpfpdd.dll
   C:\Windows\System32\dpfj.dll
   ```
   Or in the SDK installation directory:
   ```cmd
   C:\Program Files\DigitalPersona\U.are.U SDK\Windows\Lib\x64\
   ```
5. Plug the U.are.U fingerprint scanner into a USB 2.0 or 3.0 port.
6. Open **Device Manager** -> **Biometric devices**. Confirm that "DigitalPersona U.are.U Fingerprint Reader" is listed without warning icons.

---

## 3. Application Setup (from Source)

1. Clone or extract the repository:
   ```cmd
   git clone <repo-url>
   cd digitalpersona-bridge
   ```

2. Create a virtual environment:
   ```cmd
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Install required dependencies:
   ```cmd
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Configure environment variables (optional):
   ```cmd
   copy .env.example .env
   ```
   Edit `.env` to configure your API endpoint or terminal device ID.

5. Run the application:
   ```cmd
   python main.py
   ```

---

## 4. Packaging Standalone Windows Executable

To bundle the application into a single standalone `.exe` installer:

```cmd
.venv\Scripts\activate
pip install pyinstaller
pyinstaller packaging\digitalpersona-bridge-windows.spec
```

The compiled standalone executable will be generated at:
```
dist\DigitalPersonaBridge.exe
```

---

## 5. Troubleshooting Windows Deployment

- **"Scanner not detected"**:
  - Unplug scanner, wait 5 seconds, and plug into another USB port.
  - Verify that the blue LED flashes briefly on initial plug-in.
  - Check Windows Device Manager for driver error code 10 or 28.
- **"SDK libraries not found"**:
  - Ensure `dpfpdd.dll` and `dpfj.dll` are in `C:\Windows\System32\` or specify `SDK_OVERRIDE_PATH` in `.env`.
- **Database Access Issues**:
  - The local database defaults to `%USERPROFILE%\.digitalpersona-bridge\dp_bridge.sqlite3`.
  - Ensure your user account has write permissions to that directory.
