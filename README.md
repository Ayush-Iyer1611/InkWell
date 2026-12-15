# Inkwell

**Your files, ready for AI.** A Windows desktop interface for converting documents into Markdown for LLM workflows.

Inkwell is an independent desktop application built around Microsoft's MarkItDown Python package. It is not made, endorsed, or supported by Microsoft.

## Features

- Drag and drop files or use the file picker.
- Batch conversion queue with per-file status.
- Markdown preview and clipboard copy.
- Export as `.md` with the source filename.
- Dark, desktop-first interface.
- Conversion runs locally through MarkItDown's local-file conversion API. Cloud-backed optional features are not configured by this app.

MarkItDown supports many formats, including PDF, PowerPoint, Word, Excel, images, audio, HTML, CSV, JSON, XML, ZIP and EPUB. Exact support depends on optional dependencies and source-file structure. Image captioning and some audio transcription capabilities may require external services when separately configured.

## Windows setup

1. Install Python 3.10 through 3.14 from https://www.python.org/downloads/. Enable **Add Python to PATH**.
2. Extract this folder to a writable location.
3. Double-click `run_windows.bat`. The script creates a virtual environment, installs dependencies and launches the app.

The first installation downloads Python packages and may take several minutes. An internet connection is required for installation.

## Build a Windows executable

Double-click `build_exe.bat` after the initial setup. The distributable folder will be:

`dist\Inkwell\Inkwell.exe`

Keep the complete `dist\Inkwell` folder together when moving or distributing the build. This onedir package is more reliable for the broad set of format-specific dependencies than a single-file executable. Build on Windows for a Windows executable.

## Usage

1. Add files by dropping them into the application or selecting **Add files**.
2. Select **Convert queue**.
3. Select any converted item to inspect its Markdown.
4. Use **Copy** or **Export .md**.

## Attribution and licensing

The conversion engine is **MarkItDown**, developed by **Microsoft Corporation** and contributors.

- Project: https://github.com/microsoft/markitdown
- License: MIT License
- Copyright: Copyright (c) Microsoft Corporation

MarkItDown's MIT license permits use, modification and redistribution, subject to retaining the copyright and permission notice. The upstream license text is reproduced in `THIRD_PARTY_NOTICES.md`.

Inkwell's UI and integration code are a separate, independently created work. Inkwell is not an official Microsoft product, and the name and visual identity are not intended to imply Microsoft endorsement. Microsoft names and marks remain the property of their respective owners.

## Privacy and security

The application calls MarkItDown's `convert_local()` for local file paths and does not upload source documents as part of its default conversion flow. MarkItDown notes that conversion operates with the privileges of the current process. Only convert files you trust. Optional cloud-powered functionality is not enabled in this app.

## Project structure

- `app.py`: desktop interface and conversion workflow
- `requirements.txt`: Python dependencies
- `run_windows.bat`: create environment, install and run
- `build_exe.bat`: package Windows executable
- `THIRD_PARTY_NOTICES.md`: third-party attribution and licence