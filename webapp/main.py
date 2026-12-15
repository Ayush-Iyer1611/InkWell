from __future__ import annotations

import os
import tempfile
import httpx
from pathlib import Path

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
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


app.mount("/", StaticFiles(directory=APP_DIR / "static", html=True), name="static")
