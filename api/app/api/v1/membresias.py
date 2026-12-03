from fastapi import APIRouter, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.membresias import MembresiaCrearRequest

router = APIRouter(prefix="/membresias", tags=[tags.MEMBRESIAS])


@router.get("", summary="Listar membresías")
async def listar_membresias(pg: PG):
    return lista(await pg.call_list("sp_membresias_listar"))


@router.post("", status_code=status.HTTP_201_CREATED, summary="Crear membresía a partir de un plan")
async def crear_membresia(payload: MembresiaCrearRequest, pg: PG):
    row = await pg.call_out(
        "sp_membresia_crear",
        [payload.numero_documento, payload.id_plan, payload.fecha_inicio],
    )
    return {
        "mensaje": "Membresía creada correctamente mediante sp_membresia_crear.",
        "id_membresia": row["p_id_membresia"],
    }


@router.get("/{id_membresia}/pagos", summary="Listar pagos de una membresía")
async def listar_pagos_membresia(id_membresia: int, pg: PG):
    data = await pg.call_list("sp_pagos_membresia_listar", [id_membresia])
    return lista(data, id_membresia=id_membresia)
