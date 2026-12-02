#!/usr/bin/env bash

set -e

cd "$(dirname "$0")"

echo
echo "=========================================="
echo "             SHOCKWAVETR 2.0"
echo "              LINUX LAUNCHER"
echo "=========================================="
echo

if ! command -v python3 >/dev/null 2>&1; then
    echo "[ERROR] Python 3 was not found."
    exit 1
fi

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
    echo "[ERROR] Python 3.9 or newer is required."
    exit 1
fi

if ! python3 -m venv --help >/dev/null 2>&1; then
    echo "[ERROR] Python venv support is missing."
    echo "Install it using your system package manager."
    exit 1
fi

if [ ! -f ".venv/bin/python" ]; then
    echo "[1/3] Creating virtual environment..."
    python3 -m venv .venv
else
    echo "[1/3] Virtual environment already exists."
fi

STAMP=".venv/.requirements.stamp"

if [ ! -f "$STAMP" ] || ! cmp -s requirements.txt "$STAMP"; then
    echo "[2/3] Installing requirements..."
    .venv/bin/python -m pip install --quiet -r requirements.txt
    cp requirements.txt "$STAMP"
else
    echo "[2/3] Requirements are up to date."
fi

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "      Created a local .env file (optional settings)."
fi

echo "[3/3] Starting ShockwaveTR..."
echo

exec .venv/bin/python -m shockwavetr "$@"
