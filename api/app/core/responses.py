"""Constructores de respuestas JSON compartidos por los routers."""

from typing import Any


def lista(data: list[Any], **antes: Any) -> dict[str, Any]:
    """{...antes, "total": n, "data": [...]} (mismo formato que usaba cada router)."""
    return {**antes, "total": len(data), "data": data}
