"""Portal visual de documentación (static/docs.html)."""

from functools import cache
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse

router = APIRouter(include_in_schema=False)

_DOCS_PATH = Path(__file__).resolve().parent.parent / "static" / "docs.html"


@cache
def _docs_html() -> str:
    return _DOCS_PATH.read_text(encoding="utf-8")


@router.get("/docs", response_class=HTMLResponse)
async def portal_docs() -> HTMLResponse:
    return HTMLResponse(content=_docs_html())


@router.get("/")
async def raiz() -> RedirectResponse:
    return RedirectResponse(url="/docs")
