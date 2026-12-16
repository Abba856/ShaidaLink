#!/usr/bin/env bash
# ==============================================================================
# DigitalPersona Bridge - Application Launcher Script
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${SCRIPT_DIR}"

if [ -f ".venv/bin/python" ]; then
    PYTHON_EXEC=".venv/bin/python"
else
    PYTHON_EXEC="python3"
fi

echo "Launching DigitalPersona Bridge via ${PYTHON_EXEC}..."
exec "${PYTHON_EXEC}" main.py "$@"
