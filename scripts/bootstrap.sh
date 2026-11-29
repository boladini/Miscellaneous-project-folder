#!/usr/bin/env bash
# Idempotent per-run setup for a fresh cloud session: install deps if missing, run the smoke test.
# Uses `python3 -m pip` on purpose: on some images `pip` belongs to a different Python.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! python3 -c "import trafilatura, fpdf, requests, cryptography" >/dev/null 2>&1; then
  python3 -m pip install --quiet -r scripts/requirements.txt
  # Some images ship a cryptography build whose cffi backend is missing; trafilatura needs it.
  python3 -c "import cryptography.hazmat.bindings._rust" >/dev/null 2>&1 \
    || python3 -m pip install --quiet --force-reinstall cffi
fi

python3 scripts/tests/test_smoke.py
