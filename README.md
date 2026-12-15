# Inkwell

Inkwell's original application code is released under the MIT License. Third-party components remain under their respective licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Contributions are welcome.

**Your files, ready for AI.** A browser-based document conversion workspace powered by Microsoft's open-source MarkItDown engine.

## Web app

Inkwell is installable as a Progressive Web App (PWA). Open the deployed site in Chrome or Edge, then use the install icon at the right side of the address bar (or the browser menu > Cast, save and share > Install page as app). You can also use the **Install app** button inside the workspace when your browser offers installation. It installs Inkwell as a desktop app without downloading a new installer each time. The interface shell is cached for faster repeat visits; document conversion still requires an internet connection.

Inkwell now includes a responsive web application. Deploy it from this repository with [Render](https://render.com):

1. Sign in to Render and choose **New > Blueprint**.
2. Connect the `Ayush-Iyer1611/InkWell` GitHub repository.
3. Render detects `render.yaml` and provisions the `inkwell-web` service.
4. Wait for the Docker build and deployment to finish, then open the `onrender.com` URL shown by Render.

The service uses the included Dockerfile and FastAPI backend. Pushes to the connected branch can automatically redeploy the site, so you do not need to download a new desktop build for each update.

### File compression

Inkwell can package multiple files into lossless `.7z` (LZMA2) and `.zip` (DEFLATE) archives. Original files are never modified. Extracting an archive reproduces the input file bytes. Compression ratios depend on file content; already-compressed formats such as JPEG, MP4 and many PDFs may show little or no reduction. This is archive compression, not a lossy image optimizer. The web service enforces a combined upload size limit via `MAX_UPLOAD_MB`.

### Accounts and sign-in

The application includes a Supabase-ready sign-in and account creation screen. To enable real accounts:

1. Create a project at [Supabase](https://supabase.com/).
2. In Supabase, open **Project Settings > API** and copy the Project URL and publishable/anon key.
3. In Render, open the `inkwell-web` service, then **Environment**.
4. Add `SUPABASE_URL` and `SUPABASE_ANON_KEY` with those values, then redeploy.
5. In Supabase Authentication URL configuration, add your deployed Render URL as the site URL and allowed redirect URL.

The anon/publishable key is intended for browser use. Never put a Supabase service-role key in the frontend or in these variables. When both settings are present, conversion requests are checked against Supabase Auth. Without them, the app remains available in guest mode.

### Web app features

- Responsive browser UI with drag-and-drop and multi-file queue.
- MarkItDown conversion on the server, with Markdown preview, copy and download.
- Recent exports stored in the current browser's local storage, with download-again support.
- Supabase-ready sign-in and account creation, with guest access until configured.
- About page explaining the product, technology stack and creator.
- Uploaded temporary files are deleted from the server after each conversion.
- Upload limit defaults to 50 MB per file and can be changed with `MAX_UPLOAD_MB`.

**Privacy note:** Unlike the former desktop application, the web version sends the selected file to the Inkwell server for conversion. The server writes a temporary copy, processes it, and deletes that temporary file after conversion. The Markdown result is returned to your browser. Export history and saved Markdown are stored in that browser's local storage. Do not upload confidential or sensitive documents to a public deployment.

The default Render free instance may sleep when idle and can take a little time to wake up. Availability and free-tier terms are controlled by Render.

## Run locally

Requirements: Python 3.12+.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements-web.txt
uvicorn webapp.main:app --reload
``

Open http://127.0.0.1:8000.

## Desktop application

The repository also retains the earlier PySide6 Windows desktop application and its build workflow. The web app is the recommended path for updates without repeated downloads.

## Credits and licensing

Inkwell is an independent application created by Ayush Iyer. Its conversion engine is **MarkItDown**, developed by **Microsoft Corporation and contributors**.

- Upstream project: https://github.com/microsoft/markitdown
- Upstream licence: MIT
- Copyright: Copyright (c) Microsoft Corporation

The MIT copyright and permission notice is retained in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Inkwell is not made, endorsed, sponsored or supported by Microsoft.
