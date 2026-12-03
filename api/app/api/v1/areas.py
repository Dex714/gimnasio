from fastapi import APIRouter

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG

router = APIRouter(prefix="/areas", tags=[tags.EQUIPOS])


@router.get("", summary="Listar áreas del gimnasio")
async def listar_areas(pg: PG):
    return lista(await pg.call_list("sp_areas_listar"))
