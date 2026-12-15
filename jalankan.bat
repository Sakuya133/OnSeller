@echo off
rem Klik dua kali untuk menjalankan OnSeller di Windows.
cd /d "%~dp0"
if not exist .env (
  copy .env.example .env >nul
  echo File .env baru dibuat. Isi NEO4J_PASSWORD di file itu, lalu jalankan lagi.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe python -m venv .venv
.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Gagal memasang paket. Pastikan Python 3.11+ terpasang dan internet tersambung.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m streamlit run app.py
pause
