from __future__ import annotations

import os
import tempfile
import shutil
import zipfile
import httpx
from pathlib import Path

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

APP_DIR = Path(__file__).resolve().parent
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
AUTH_ENABLED = bool(SUPABASE_URL and SUPABASE_ANON_KEY)

app = FastAPI(title="Inkwell", version="1.0.0")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "Inkwell"}


@app.get("/api/config")
async def public_config():
    return {
        "auth_enabled": AUTH_ENABLED,
        "supabase_url": SUPABASE_URL if AUTH_ENABLED else "",
        "supabase_anon_key": SUPABASE_ANON_KEY if AUTH_ENABLED else "",
    }


async def require_valid_session(authorization: str | None):
    if not AUTH_ENABLED:
        return
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Please sign in before converting documents.")
    token = authorization.split(" ", 1)[1].strip()
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"{SUPABASE_URL}/auth/v1/user",
                headers={"apikey": SUPABASE_ANON_KEY, "Authorization": f"Bearer {token}"},
            )
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.")
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Could not verify your account session.") from exc


def convert_file(path: str) -> str:
    from markitdown import MarkItDown

    converter = MarkItDown(enable_plugins=False)
    result = converter.convert_local(path)
    markdown = result.markdown or ""
    if not markdown.strip():
        raise ValueError("No readable text was extracted from this file.")
    return markdown


@app.post("/api/convert")
async def convert(file: UploadFile = File(...), authorization: str | None = Header(default=None)):
    await require_valid_session(authorization)
    filename = Path(file.filename or "document").name
    suffix = Path(filename).suffix[:20]
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File is larger than the {MAX_UPLOAD_MB} MB upload limit.",
        )

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
            temp.write(data)
            temp_path = temp.name
        markdown = await run_in_threadpool(convert_file, temp_path)
        return {"filename": filename, "markdown": markdown}
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc
    finally:
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass


@app.post("/api/compress")
async def compress_files(
    files: list[UploadFile] = File(...),
    archive_format: str = "7z",
    level: int = 5,
    authorization: str | None = Header(default=None),
):
    await require_valid_session(authorization)
    if not files:
        raise HTTPException(status_code=400, detail="Choose at least one file to compress.")
    if archive_format not in {"7z", "zip"}:
        raise HTTPException(status_code=400, detail="Choose 7z or ZIP format.")
    if level not in {1, 3, 5}:
        raise HTTPException(status_code=400, detail="Choose a supported compression level.")
    workdir = tempfile.mkdtemp(prefix="inkwell-compress-")
    total_size = 0
    stored_paths = []
    used_names = set()
    try:
        for index, upload in enumerate(files, start=1):
            original_name = Path(upload.filename or f"file-{index}").name
            safe_name = "".join(ch for ch in original_name if ch not in '<>:"/\\\\|?*' and ord(ch) >= 32).strip(" .") or f"file-{index}"
            candidate = safe_name
            stem, suffix = Path(safe_name).stem, Path(safe_name).suffix
            duplicate = 2
            while candidate.casefold() in used_names:
                candidate = f"{stem} ({duplicate}){suffix}"
                duplicate += 1
            used_names.add(candidate.casefold())
            destination = os.path.join(workdir, f"input-{index:04d}")
            size = 0
            with open(destination, "wb") as output:
                while True:
                    chunk = await upload.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    total_size += len(chunk)
                    if total_size > MAX_UPLOAD_BYTES:
                        raise HTTPException(status_code=413, detail=f"Combined upload exceeds the {MAX_UPLOAD_MB} MB limit.")
                    output.write(chunk)
            if size == 0:
                raise HTTPException(status_code=400, detail=f"{safe_name} is empty.")
            stored_paths.append((destination, candidate))

        archive_name = "Inkwell-Archive." + archive_format
        archive_path = os.path.join(workdir, archive_name)
        if archive_format == "7z":
            import py7zr
            with py7zr.SevenZipFile(archive_path, mode="w", filters=[{"id": py7zr.FILTER_LZMA2, "preset": level}]) as archive:
                for source_path, archive_entry in stored_paths:
                    archive.write(source_path, arcname=archive_entry)
            media_type = "application/x-7z-compressed"
        else:
            zip_level = 9 if level == 5 else level
            with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=zip_level) as archive:
                for source_path, archive_entry in stored_paths:
                    archive.write(source_path, arcname=archive_entry)
            media_type = "application/zip"

        return FileResponse(
            archive_path,
            media_type=media_type,
            filename=archive_name,
            background=BackgroundTask(shutil.rmtree, workdir, ignore_errors=True),
        )
    except HTTPException:
        shutil.rmtree(workdir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(workdir, ignore_errors=True)
        raise HTTPException(status_code=422, detail=f"Compression failed: {type(exc).__name__}: {exc}") from exc


app.mount("/", StaticFiles(directory=APP_DIR / "static", html=True), name="static")
