@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
  echo Run run_windows.bat first to install dependencies.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pyinstaller
pyinstaller --noconfirm --clean --windowed --name Inkwell --icon=assets/inkwell.ico --add-data "assets/inkwell.ico;assets" --collect-all markitdown --collect-all magika --collect-all onnxruntime --collect-all PySide6 app.py
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
echo Build complete: dist\Inkwell\Inkwell.exe
pause
