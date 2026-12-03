from typing import Optional

from fastapi import APIRouter, Query, status

from app.api.pagination import Paginacion
from app.api.v1 import tags
from app.db.deps import PG, Mongo
from app.db.mongo import fetch_docs
from app.schemas.mongo import AsistenciaEntradaRequest, AsistenciaSalidaRequest
from app.services import asistencias as servicio

router = APIRouter(prefix="/asistencias", tags=[tags.MONGO])


@router.get("", summary="Listar asistencias")
async def listar_asistencias(
    mongo: Mongo,
    page: Paginacion,
    id_membresia: Optional[int] = Query(default=None, gt=0),
    solo_abiertas: bool = Query(default=False),
):
    filtro: dict[str, object] = {}
    if id_membresia is not None:
        filtro["id_membresia"] = id_membresia
    if solo_abiertas:
        filtro["fecha_hora_salida"] = None

    cursor = mongo.get_database()["asistencias"].find(filtro).sort("fecha_hora_entrada", -1)
    docs = await fetch_docs(cursor, page.skip, page.limit)
    return {"total": len(docs), "data": docs}


@router.post("/entrada", status_code=status.HTTP_201_CREATED, summary="Registrar entrada al gimnasio")
async def registrar_entrada(payload: AsistenciaEntradaRequest, pg: PG, mongo: Mongo):
    asistencia = await servicio.registrar_entrada(payload.id_membresia, pg, mongo)
    return {"mensaje": "Entrada registrada.", "data": asistencia}


@router.post("/salida", summary="Registrar salida del gimnasio")
async def registrar_salida(payload: AsistenciaSalidaRequest, mongo: Mongo):
    asistencia = await servicio.registrar_salida(payload.id_membresia, mongo)
    return {"mensaje": "Salida registrada.", "data": asistencia}
