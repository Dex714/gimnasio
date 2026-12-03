from fastapi import APIRouter

from app.api.v1 import tags
from app.db.deps import PG

router = APIRouter(prefix="/catalogos", tags=[tags.AUTH])


@router.get("/tipos-documento", summary="Listar tipos de documento (requiere sql/complemento_api.sql)")
async def listar_tipos_documento(pg: PG):
    return {"data": await pg.call_json("sp_tipos_documento_listar")}


@router.get("/metodos-pago", summary="Listar métodos de pago (requiere sql/complemento_api.sql)")
async def listar_metodos_pago(pg: PG):
    return {"data": await pg.call_json("sp_metodos_pago_listar")}
