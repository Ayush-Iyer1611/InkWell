# Inkwell

<p align="center">
  <strong>Your files, ready for AI.</strong><br>
  A Windows desktop workspace for turning documents into clean, usable Markdown.
</p>

<p align="center">
  <a href="https://github.com/Ayush-Iyer1611/InkWell/releases/latest">Download for Windows</a> ·
  <a href="https://github.com/microsoft/markitdown">Powered by Microsoft MarkItDown</a>
</p>

## Get the Windows app

**You do not need to use a terminal.** Download the latest `Inkwell-Windows-x64.zip` from the [Releases page](https://github.com/Ayush-Iyer1611/InkWell/releases/latest), extract it, and open the `Inkwell` folder.

1. Download the latest Windows ZIP from Releases.
2. Right-click the ZIP and choose **Extract All**.
3. Open the extracted folder and run `Install_Inkwell.bat`.
4. Inkwell is installed under your Windows user profile. A desktop shortcut and Start Menu shortcut are created.
5. Open Inkwell from the Start Menu or desktop. To keep it on your taskbar, launch it, right-click its taskbar icon, and choose **Pin to taskbar**.

The app runs as a normal Windows desktop application. The terminal is not part of everyday use. The installer script may briefly show a command window while it installs the app.

## What it does

- Drag and drop files or browse to select them.
- Convert multiple files in a queue.
- Preview the generated Markdown.
- Copy Markdown to the clipboard.
- Export Markdown files using the source filename.
- Run local-file conversion on your computer.

MarkItDown supports a broad range of inputs, including PDF, Word, PowerPoint, Excel, images, audio, HTML, CSV, JSON, XML, ZIP, EPUB and more. Format support can depend on optional dependencies and source-file structure. Some advanced image/audio features in the upstream project may require external services. Inkwell's default conversion flow does not configure cloud services.

## Build it yourself

Requirements: Windows 10/11 and Python 3.10 through 3.14.

1. Clone this repository or download the source.
2. Run `run_windows.bat` to create a virtual environment, install dependencies and launch the app.
3. Run `build_exe.bat` to build a Windows executable folder at `dist\\Inkwell\\Inkwell.exe`.

The distributable is built on Windows using PyInstaller. The GitHub Actions workflow builds a Windows x64 package and attaches it to each versioned GitHub Release.

## Taskbar and desktop access

Inkwell is a standard desktop app, not a browser tab. After installation, use the desktop or Start Menu shortcut. For persistent taskbar access, launch Inkwell and pin its running taskbar icon using Windows' **Pin to taskbar** command. Windows controls taskbar pinning, so the installer does not attempt to bypass that user-controlled setting.

## Privacy and security

Inkwell passes local file paths to MarkItDown's `convert_local()` API. The default workflow does not upload documents. MarkItDown operates with the permissions of the current user, so only convert files you trust. Optional cloud-backed capabilities are not enabled by this app.

## Credits and licensing

Inkwell is an independent desktop application created by Ayush Iyer. Its conversion engine is **MarkItDown**, developed by **Microsoft Corporation and contributors**.

- Upstream project: https://github.com/microsoft/markitdown
- Upstream licence: MIT
- Copyright: Copyright (c) Microsoft Corporation

The MIT copyright and permission notice is retained in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Inkwell is not made, endorsed, sponsored or supported by Microsoft. Microsoft names and marks remain the property of their respective owners.

## Project layout

- `app.py`: PySide6 desktop application
- `requirements.txt`: Python dependencies
- `run_windows.bat`: source setup and launch
- `build_exe.bat`: local Windows executable build
- `Install_Inkwell.bat`: install the built app and create shortcuts
- `.github/workflows/windows-release.yml`: automated Windows build and release packaging
- `THIRD_PARTY_NOTICES.md`: third-party licence notices

## Support

Report bugs or request features through [GitHub Issues](https://github.com/Ayush-Iyer1611/InkWell/issues).
