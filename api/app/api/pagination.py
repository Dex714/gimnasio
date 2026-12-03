"""Paginación opcional: sin parámetros se devuelve todo (comportamiento original)."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query


@dataclass(frozen=True)
class Page:
    skip: int = 0
    limit: int | None = None


def _page(
    skip: Annotated[int, Query(ge=0, description="Documentos a omitir")] = 0,
    limit: Annotated[
        int | None,
        Query(ge=1, le=1000, description="Máximo de documentos a devolver (omitir = todos)"),
    ] = None,
) -> Page:
    return Page(skip=skip, limit=limit)


Paginacion = Annotated[Page, Depends(_page)]
