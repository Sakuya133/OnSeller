#!/usr/bin/env bash
# Satu perintah untuk menjalankan OnSeller (Linux/macOS): siapkan .venv kalau perlu, lalu jalankan.
set -e
cd "$(dirname "$0")"
if [ ! -f .env ]; then
  cp .env.example .env
  echo "File .env baru dibuat. Isi NEO4J_PASSWORD di file itu, lalu jalankan lagi."
  exit 1
fi
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  echo "Butuh Python 3.11 atau lebih baru."
  exit 1
fi
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
exec .venv/bin/python -m streamlit run app.py
