#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 -m venv .build-venv
source .build-venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt

rm -rf build dist
pyinstaller --noconfirm --clean --windowed \
  --name nasa-apod-desktop \
  --icon assets/apod-icon.png \
  --collect-all PySide6 \
  --collect-all shiboken6 \
  main.py

echo "Build complete: $ROOT/dist/nasa-apod-desktop/"
