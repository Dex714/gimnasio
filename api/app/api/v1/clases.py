from fastapi import APIRouter, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.clases import ClaseCrearRequest, ClaseInscribirRequest

router = APIRouter(prefix="/clases", tags=[tags.CLASES])


@router.get("", summary="Listar clases programadas")
async def listar_clases(pg: PG):
    return lista(await pg.call_list("sp_clases_listar"))


@router.post("", status_code=status.HTTP_201_CREATED, summary="Programar una clase")
async def crear_clase(payload: ClaseCrearRequest, pg: PG):
    # La columna de PostgreSQL no guarda zona horaria: se conserva la hora tal como
    # llegó (hora de pared) descartando el offset, igual que la versión anterior.
    inicio = payload.fecha_hora_inicio.replace(tzinfo=None)
    fin = payload.fecha_hora_fin.replace(tzinfo=None)
    row = await pg.call_out(
        "sp_clase_crear",
        [
            payload.nombre,
            inicio,
            fin,
            payload.capacidad_maxima,
            payload.descripcion,
            payload.id_empleado,
        ],
    )
    return {
        "mensaje": "Clase programada correctamente mediante sp_clase_crear.",
        "id_clase": row["p_id_clase"],
    }


@router.get("/{id_clase}/inscritos", summary="Listar clientes inscritos en una clase")
async def listar_inscritos_clase(id_clase: int, pg: PG):
    data = await pg.call_list("sp_clase_inscritos_listar", [id_clase])
    return lista(data, id_clase=id_clase)


@router.post(
    "/{id_clase}/inscribir",
    status_code=status.HTTP_201_CREATED,
    summary="Inscribir cliente a una clase",
)
async def inscribir_cliente_clase(id_clase: int, payload: ClaseInscribirRequest, pg: PG):
    await pg.call_void("sp_clase_inscribir_cliente", [payload.numero_documento, id_clase])
    return {
        "mensaje": "Inscripción registrada correctamente mediante sp_clase_inscribir_cliente.",
        "id_clase": id_clase,
        "numero_documento": payload.numero_documento,
    }
