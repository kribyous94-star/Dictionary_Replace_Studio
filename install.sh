#!/usr/bin/env bash
# install.sh — Create a virtual environment and install all dependencies
# Usage: bash install.sh

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"
REQUIREMENTS="$PROJECT_DIR/requirements.txt"

echo "=== Dictionary Replace Studio — Installation ==="
echo ""

# ------------------------------------------------------------------ #
# Check Python 3.11+                                                  #
# ------------------------------------------------------------------ #
PYTHON=""
for cmd in python3.13 python3.12 python3.11 python3; do
    if command -v "$cmd" &>/dev/null; then
        version=$("$cmd" -c "import sys; print(sys.version_info[:2])")
        major=$("$cmd" -c "import sys; print(sys.version_info.major)")
        minor=$("$cmd" -c "import sys; print(sys.version_info.minor)")
        if [ "$major" -ge 3 ] && [ "$minor" -ge 11 ]; then
            PYTHON="$cmd"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo "[ERROR] Python 3.11 or higher is required but was not found."
    echo "        Install it from https://www.python.org/downloads/ or via your package manager:"
    echo "          sudo apt install python3.11   # Debian/Ubuntu"
    echo "          sudo dnf install python3.11   # Fedora"
    echo "          brew install python@3.11      # macOS"
    exit 1
fi

echo "[OK] Using Python: $($PYTHON --version)"

# ------------------------------------------------------------------ #
# Create virtual environment                                          #
# ------------------------------------------------------------------ #
if [ -d "$VENV_DIR" ]; then
    echo "[INFO] Virtual environment already exists at .venv — skipping creation."
else
    echo "[INFO] Creating virtual environment at .venv …"
    "$PYTHON" -m venv "$VENV_DIR"
    echo "[OK] Virtual environment created."
fi

# ------------------------------------------------------------------ #
# Activate and upgrade pip                                            #
# ------------------------------------------------------------------ #
# shellcheck source=/dev/null
source "$VENV_DIR/bin/activate"

echo "[INFO] Upgrading pip …"
pip install --upgrade pip --quiet

# ------------------------------------------------------------------ #
# Install dependencies                                                #
# ------------------------------------------------------------------ #
if [ ! -f "$REQUIREMENTS" ]; then
    echo "[ERROR] requirements.txt not found at: $REQUIREMENTS"
    exit 1
fi

echo "[INFO] Installing dependencies from requirements.txt …"
pip install -r "$REQUIREMENTS"

echo ""
echo "=== Installation complete! ==="
echo ""
echo "To launch the application run:"
echo "    bash run.sh"
echo ""
