@echo off
rem Builds dist\PriceOverlay.exe in its own Python environment
cd /d "%~dp0"
python -m venv .venv || exit /b 1
.venv\Scripts\python -m pip install -r src\requirements.txt pyinstaller==6.22.3 || exit /b 1
.venv\Scripts\python -m PyInstaller --noconfirm --clean src\PriceOverlay.spec || exit /b 1
certutil -hashfile dist\PriceOverlay.exe SHA256
