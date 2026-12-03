from fastapi import APIRouter, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.equipos import MantenimientoCrearRequest

router = APIRouter(prefix="/mantenimientos", tags=[tags.EQUIPOS])


@router.get("", summary="Listar mantenimientos")
async def listar_mantenimientos(pg: PG):
    return lista(await pg.call_list("sp_mantenimientos_listar"))


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Registrar mantenimiento (sincroniza estado del equipo vía trigger)",
)
async def crear_mantenimiento(payload: MantenimientoCrearRequest, pg: PG):
    row = await pg.call_out(
        "sp_mantenimiento_crear",
        [
            payload.id_equipo,
            payload.id_empleado,
            payload.fecha_mantenimiento,
            payload.tipo_mantenimiento,
            payload.descripcion,
            payload.costo,
            payload.estado,
        ],
    )
    return {
        "mensaje": "Mantenimiento registrado y estado del equipo sincronizado vía trigger.",
        "id_mantenimiento": row["p_id_mantenimiento"],
    }
