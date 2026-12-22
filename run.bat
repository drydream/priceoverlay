@echo off
title Price Overlay
cd /d "%~dp0"
python -c "import cv2, numpy, PIL" 2>nul || python -m pip install -r src\requirements.txt
start "" pythonw src\app.py
