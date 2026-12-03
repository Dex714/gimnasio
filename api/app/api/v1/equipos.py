from fastapi import APIRouter, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.equipos import EquipoCrearRequest

router = APIRouter(prefix="/equipos", tags=[tags.EQUIPOS])


@router.get("", summary="Listar equipos y máquinas")
async def listar_equipos(pg: PG):
    return lista(await pg.call_list("sp_equipos_listar"))


@router.post("", status_code=status.HTTP_201_CREATED, summary="Registrar nuevo equipo")
async def crear_equipo(payload: EquipoCrearRequest, pg: PG):
    row = await pg.call_out(
        "sp_equipo_crear",
        [payload.nombre, payload.marca, payload.fecha_adquisicion, payload.id_area],
    )
    return {
        "mensaje": "Equipo registrado correctamente mediante sp_equipo_crear.",
        "id_equipo": row["p_id_equipo"],
    }
