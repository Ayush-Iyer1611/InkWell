@echo off
setlocal
set "SOURCE=%~dp0Inkwell"
set "TARGET=%LOCALAPPDATA%\Programs\Inkwell"
if not exist "%SOURCE%\Inkwell.exe" (
  echo Inkwell.exe was not found. Please extract the complete Windows release ZIP first.
  pause
  exit /b 1
)
if not exist "%TARGET%" mkdir "%TARGET%"
xcopy "%SOURCE%\*" "%TARGET%\" /E /I /Y >nul
set "SHORTCUT=%USERPROFILE%\Desktop\Inkwell.lnk"
set "STARTMENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Inkwell.lnk"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut('%SHORTCUT%'); $s.TargetPath='%TARGET%\Inkwell.exe'; $s.WorkingDirectory='%TARGET%'; $s.Description='Inkwell, your files ready for AI'; $s.Save(); $s=$w.CreateShortcut('%STARTMENU%'); $s.TargetPath='%TARGET%\Inkwell.exe'; $s.WorkingDirectory='%TARGET%'; $s.Description='Inkwell, your files ready for AI'; $s.Save()"
if errorlevel 1 (
  echo Installation completed, but Windows could not create the shortcuts automatically.
  pause
  exit /b 1
)
echo.
echo Inkwell has been installed.
echo Open it from your Desktop or Start Menu.
echo To pin it: launch Inkwell, right-click its taskbar icon, then select Pin to taskbar.
start "" "%TARGET%\Inkwell.exe"
