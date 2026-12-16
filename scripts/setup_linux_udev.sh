#!/usr/bin/env bash
# ==============================================================================
# DigitalPersona Bridge - Linux USB Udev Rules Setup Script
# Configures read/write permissions for DigitalPersona U.are.U 4500 and 5000 readers
# ==============================================================================

set -euo pipefail

RULES_FILE="/etc/udev/rules.d/99-digitalpersona-uareu.rules"

echo "Setting up DigitalPersona Udev rules at: ${RULES_FILE}"

if [ "$EUID" -ne 0 ]; then
  echo "Please run as root (or use sudo): sudo bash scripts/setup_linux_udev.sh"
  exit 1
fi

cat << 'EOF' > "${RULES_FILE}"
# DigitalPersona / Crossmatch U.are.U 4000/4000B/4500 Fingerprint Readers
SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="000a", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="0007", MODE="0666", GROUP="plugdev"

# DigitalPersona U.are.U 4500 Fingerprint Reader (Alternate PID)
SUBSYSTEM=="usb", ATTRS{idVendor}=="08ff", ATTRS{idProduct}=="0012", MODE="0666", GROUP="plugdev"

# DigitalPersona / HID U.are.U 5100 / 5160 / 5200 / 5300 Optical Readers
SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="0010", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="0011", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTRS{idVendor}=="05ba", ATTRS{idProduct}=="0013", MODE="0666", GROUP="plugdev"
EOF

# Ensure plugdev group exists
if ! getent group plugdev > /dev/null; then
  groupadd plugdev
  echo "Created group 'plugdev'."
fi

# Reload udev
udevadm control --reload-rules
udevadm trigger

echo "Udev rules successfully installed and reloaded!"
echo "If your scanner is currently plugged in, unplug and replug it now."
