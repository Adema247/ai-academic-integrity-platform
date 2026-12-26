#!/usr/bin/env sh
# macOS / Linux: ./start.sh  (needs Python 3.12 or newer)
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python) || { echo "Install Python 3.12 or newer first"; exit 1; }
[ -x .venv/bin/python ] || "$PY" -m venv .venv || exit 1
if [ ! -f .venv/installed-v1.flag ]; then
  echo "Installing libraries (first start only)..."
  .venv/bin/python -m pip install --upgrade pip >/dev/null
  .venv/bin/python -m pip install -r backend/requirements-local.txt || exit 1
  echo ok > .venv/installed-v1.flag
fi
exec .venv/bin/python run_local.py
