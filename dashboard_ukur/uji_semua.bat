@echo off
rem Menjalankan seluruh pengujian (butuh: pip install -r requirements-dev.txt dan python -m playwright install chromium)
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" ( echo Jalankan jalankan_dashboard.bat sekali terlebih dahulu. & pause & goto :eof )
".venv\Scripts\python.exe" -m unittest discover -s tests -t . -v
pause
