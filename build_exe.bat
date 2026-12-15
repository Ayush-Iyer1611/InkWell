@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat call run_windows.bat
call .venv\Scripts\activate.bat
pip install pyinstaller
pyinstaller --noconfirm --windowed --name Inkwell --collect-all markitdown --collect-all PySide6 app.py
echo Build complete: dist\Inkwell\Inkwell.exe
pause
