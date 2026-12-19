@echo off
rem Peluncur dashboard untuk Windows 11 (klik dua kali). Pemakaian pertama membutuhkan internet untuk memasang pustaka.
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Membuat lingkungan Python ^(.venv^)...
  %PY% -m venv .venv || goto :galat
)
echo [2/3] Memeriksa dan memasang pustaka...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt || goto :galat
echo [3/3] Menjalankan dashboard di http://127.0.0.1:8050  ^(browser terbuka otomatis; tutup jendela ini untuk berhenti^)
".venv\Scripts\python.exe" app.py
goto :eof
:galat
echo.
echo Terjadi kesalahan. Pastikan Python 3.10 atau lebih baru terpasang ^(centang "Add python.exe to PATH"^) dan internet aktif.
pause
