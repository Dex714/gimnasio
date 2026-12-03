from fastapi import APIRouter, HTTPException, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.personas import ClienteCrearRequest

router = APIRouter(prefix="/clientes", tags=[tags.CLIENTES])


@router.get("", summary="Listar todos los clientes")
async def listar_clientes(pg: PG):
    return lista(await pg.call_list("sp_clientes_listar"))


@router.get("/{numero_documento}", summary="Consultar cliente por documento")
async def consultar_cliente(numero_documento: str, pg: PG):
    cliente = await pg.call_json("sp_cliente_consultar", [numero_documento])
    if cliente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró un cliente con el documento '{numero_documento}'.",
        )
    return {"data": cliente}


@router.get("/{numero_documento}/existe", summary="Verificar si un cliente activo existe")
async def verificar_cliente_existe(numero_documento: str, pg: PG):
    existe = await pg.call_scalar_function("fn_cliente_existe", [numero_documento])
    return {"numero_documento": numero_documento, "activo": bool(existe)}


@router.get(
    "/{numero_documento}/derecho-rutina",
    summary="Verificar vista v_cliente_con_derecho_rutina (requiere sql/complemento_api.sql)",
)
async def verificar_derecho_rutina(numero_documento: str, pg: PG):
    tiene_derecho = await pg.call_scalar_function(
        "fn_cliente_tiene_derecho_rutina", [numero_documento]
    )
    return {"numero_documento": numero_documento, "incluye_rutina": bool(tiene_derecho)}


@router.post("", status_code=status.HTTP_201_CREATED, summary="Registrar nuevo cliente")
async def crear_cliente(payload: ClienteCrearRequest, pg: PG):
    await pg.call_void(
        "sp_cliente_crear",
        [
            payload.numero_documento,
            payload.id_tipo_documento,
            payload.nombre1,
            payload.nombre2,
            payload.apellido1,
            payload.apellido2,
        ],
    )
    return {
        "mensaje": "Cliente registrado correctamente mediante sp_cliente_crear.",
        "numero_documento": payload.numero_documento,
    }
