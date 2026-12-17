"""HTTP route serving the static HTML/vanilla JS web page (T-13, FR-9)."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(tags=["Web UI"])

INDEX_HTML_PATH = Path(__file__).resolve().parents[2] / "static" / "index.html"


@router.get("/", response_class=FileResponse)
def serve_web_ui() -> FileResponse:
    """Serve the single-page URL shortener web UI."""
    return FileResponse(INDEX_HTML_PATH, media_type="text/html; charset=utf-8")
