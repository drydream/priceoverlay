@echo off
rem Builds dist\RitualPriceOverlay.exe in its own Python environment
cd /d "%~dp0"
python -m venv .venv || exit /b 1
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller==6.22.3 || exit /b 1
.venv\Scripts\pyinstaller --noconfirm --clean RitualPriceOverlay.spec || exit /b 1
certutil -hashfile dist\RitualPriceOverlay.exe SHA256
