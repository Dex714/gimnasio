from fastapi import APIRouter, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.personas import EmpleadoCrearRequest

router = APIRouter(prefix="/empleados", tags=[tags.EMPLEADOS])


@router.get("", summary="Listar empleados")
async def listar_empleados(pg: PG):
    return lista(await pg.call_list("sp_empleados_listar"))


@router.post("", status_code=status.HTTP_201_CREATED, summary="Registrar nuevo empleado")
async def crear_empleado(payload: EmpleadoCrearRequest, pg: PG):
    row = await pg.call_out(
        "sp_empleado_crear",
        [
            payload.numero_documento,
            payload.id_tipo_documento,
            payload.nombre1,
            payload.nombre2,
            payload.apellido1,
            payload.apellido2,
            payload.cargo,
            payload.salario,
        ],
    )
    return {
        "mensaje": "Empleado registrado correctamente mediante sp_empleado_crear.",
        "id_empleado": row["p_id_empleado"],
    }
