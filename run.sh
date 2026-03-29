#!/usr/bin/env bash
# run.sh — Activate the virtual environment and launch Dictionary Replace Studio
# Usage: bash run.sh

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"
APP_ENTRY="$PROJECT_DIR/dictionary_replace_studio/main.py"

# ------------------------------------------------------------------ #
# Sanity checks                                                       #
# ------------------------------------------------------------------ #
if [ ! -d "$VENV_DIR" ]; then
    echo "[ERROR] Virtual environment not found."
    echo "        Run the installer first:"
    echo "            bash install.sh"
    exit 1
fi

if [ ! -f "$APP_ENTRY" ]; then
    echo "[ERROR] Application entry point not found: $APP_ENTRY"
    exit 1
fi

# ------------------------------------------------------------------ #
# Activate and launch                                                 #
# ------------------------------------------------------------------ #
# shellcheck source=/dev/null
source "$VENV_DIR/bin/activate"

echo "[INFO] Starting Dictionary Replace Studio …"
exec python "$APP_ENTRY" "$@"
