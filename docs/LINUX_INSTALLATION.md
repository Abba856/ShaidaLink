# Linux Installation Guide: DigitalPersona Bridge

This guide details installation, Linux kernel drivers, USB permissions, and systemd deployment on Ubuntu, Debian, Fedora, and RHEL.

---

## 1. Prerequisites

- **Distributions:** Ubuntu 22.04 / 24.04 LTS, Fedora 39 / 40 / 45, Debian 12, RHEL 9
- **Python:** Python 3.10 to 3.15
- **Hardware:** DigitalPersona U.are.U 4500, 5100, 5200, or 5300
- **Build Tools:** `gcc`, `make`, `libusb-1.0-0-dev`

---

## 2. USB Permissions (Udev Rules)

By default, Linux limits raw USB access to the root user. To allow desktop operators to read the fingerprint scanner without root privileges:

1. Execute the provided udev setup script:
   ```bash
   sudo bash scripts/setup_linux_udev.sh
   ```
2. Or manually create `/etc/udev/rules.d/99-digitalpersona-uareu.rules`:
   ```udev
   # U.are.U 4000/4500
   SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="000a", MODE="0666", GROUP="plugdev"
   SUBSYSTEM=="usb", ATTRS{idVendor}=="08ff", ATTRS{idProduct}=="0012", MODE="0666", GROUP="plugdev"

   # U.are.U 5100/5200/5300
   SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="0010", MODE="0666", GROUP="plugdev"
   SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="0011", MODE="0666", GROUP="plugdev"
   SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="0013", MODE="0666", GROUP="plugdev"
   ```
3. Add your user to the `plugdev` group:
   ```bash
   sudo usermod -aG plugdev $USER
   ```
4. Reload the udev subsystem:
   ```bash
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```

---

## 3. Official DigitalPersona Linux SDK Installation

1. Acquire the **HID Global DigitalPersona U.are.U SDK for Linux** (RPM or DEB package).
2. For Fedora/RHEL:
   ```bash
   sudo rpm -ivh areu-sdk-*.rpm
   ```
3. For Ubuntu/Debian:
   ```bash
   sudo dpkg -i areu-sdk-*.deb
   ```
4. Verify that the shared libraries are registered:
   ```bash
   ls -la /usr/lib/libdpfpdd.so /usr/lib/libdpfj.so
   sudo ldconfig
   ```

---

## 4. Application Setup & Launch

1. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

2. Test hardware detection in diagnostic mode:
   ```bash
   python main.py --headless-test
   ```

3. Launch Desktop GUI:
   ```bash
   python main.py
   ```
   Or use the launcher script:
   ```bash
   bash scripts/run_app.sh
   ```

---

## 5. Linux Packaging (PyInstaller)

To compile a standalone binary distribution for Linux:

```bash
source .venv/bin/activate
pip install pyinstaller
pyinstaller packaging/digitalpersona-bridge-linux.spec
```
The executable binary will be generated in `dist/digitalpersona-bridge`.
