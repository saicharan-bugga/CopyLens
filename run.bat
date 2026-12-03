@echo off
rem Double-click this file to start the CopyLens.
cd /d "%~dp0"
python -c "import pypdf" 2>nul || python -m pip install -r requirements.txt
python app.py
pause
