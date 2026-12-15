from __future__ import annotations

import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

APP_DIR = Path(__file__).resolve().parent
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

app = FastAPI(title="Inkwell", version="1.0.0")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "Inkwell"}


def convert_file(path: str) -> str:
    from markitdown import MarkItDown

    converter = MarkItDown(enable_plugins=False)
    result = converter.convert_local(path)
    markdown = result.markdown or ""
    if not markdown.strip():
        raise ValueError("No readable text was extracted from this file.")
    return markdown


@app.post("/api/convert")
async def convert(file: UploadFile = File(...)):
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
