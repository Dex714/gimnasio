from typing import Optional

from fastapi import APIRouter, Query, status

from app.api.pagination import Paginacion
from app.api.v1 import tags
from app.db.deps import PG, Mongo
from app.db.mongo import fetch_docs
from app.schemas.mongo import RutinaCrearRequest
from app.services import rutinas as servicio

router = APIRouter(prefix="/rutinas", tags=[tags.MONGO])


@router.get("", summary="Listar rutinas (opcionalmente por cliente)")
async def listar_rutinas(
    mongo: Mongo,
    page: Paginacion,
    numero_documento: Optional[str] = Query(default=None),
):
    filtro = {"numero_documento": numero_documento} if numero_documento else {}
    cursor = mongo.get_database()["rutinas"].find(filtro).sort("fecha_creacion", -1)
    docs = await fetch_docs(cursor, page.skip, page.limit)
    return {"total": len(docs), "data": docs}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Crear rutina validando cliente en PostgreSQL y ejercicios en MongoDB",
)
async def crear_rutina(payload: RutinaCrearRequest, pg: PG, mongo: Mongo):
    rutina = await servicio.crear_rutina(payload, pg, mongo)
    return {"mensaje": "Rutina creada correctamente.", "data": rutina}
