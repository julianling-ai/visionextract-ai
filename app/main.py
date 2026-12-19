"""Local API and single-page demo for VisionExtract AI."""

import asyncio
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import AsyncOpenAI
from pydantic import BaseModel

from .vision import MAX_BYTES, Analysis, Failure, data_url, extract

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / ".env")
app = FastAPI(
    title="VisionExtract AI",
    description="Images go to the configured API and its model provider. "
    "Use only non-sensitive images you have permission to share.",
)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
DEADLINE = 45


class Error(BaseModel):
    code: str
    message: str


@app.get("/", include_in_schema=False)
def demo():
    return FileResponse(ROOT / "static" / "index.html")


@app.exception_handler(RequestValidationError)
async def missing(request, exc):
    return JSONResponse({"code": "missing_file", "message": "Choose one image file."}, 422)


@app.exception_handler(Failure)
async def failure(request, exc):
    return JSONResponse({"code": exc.code, "message": str(exc)}, exc.status)


@app.middleware("http")
async def measure(request: Request, call_next):
    if request.url.path != "/analyze":
        return await call_next(request)
    started = time.perf_counter()
    stats = request.state.stats = {"cost-usd": "N/A", "attempts": "0"}
    response = await call_next(request)
    stats["latency-ms"] = str(round((time.perf_counter() - started) * 1000))
    for name, value in stats.items():
        response.headers[f"X-{name}"] = value
    return response


ERRORS = {
    413: "Image exceeds size limits",
    415: "Unsupported image format",
    422: "Missing, multiple or corrupt files",
    502: "Provider failure or invalid output",
    503: "Rate limited or missing configuration",
    504: "Request timed out",
}


@app.post("/analyze", responses={n: {"model": Error, "description": msg} for n, msg in ERRORS.items()})
async def analyze(request: Request, file: UploadFile) -> Analysis:
    """Extract distinct object categories from one JPEG or PNG."""
    if len((await request.form()).multi_items()) != 1:
        raise Failure(422, "file_count", "Send exactly one file.")
    key, url, model = (os.getenv(name) for name in ("LLM_API_KEY", "LLM_BASE_URL", "VLM_MODEL"))
    if not key or not url or not model:
        raise Failure(503, "configuration", "Set LLM_API_KEY, LLM_BASE_URL and VLM_MODEL.")
    stats = request.state.stats
    stats["model"] = model
    try:
        async with asyncio.timeout(DEADLINE):
            data = await file.read(MAX_BYTES + 1)
            image = await asyncio.to_thread(data_url, data, file.content_type)
            async with AsyncOpenAI(api_key=key, base_url=url, max_retries=0, timeout=20) as client:
                return await extract(client, model, image, stats)
    except TimeoutError:
        raise Failure(504, "timeout", "The vision request timed out.") from None
