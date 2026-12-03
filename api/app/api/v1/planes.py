from fastapi import APIRouter

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG

router = APIRouter(prefix="/planes", tags=[tags.MEMBRESIAS])


@router.get("", summary="Listar planes disponibles")
async def listar_planes(pg: PG):
    return lista(await pg.call_list("sp_planes_listar"))
