from fastapi import APIRouter, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.inventario import VentaCrearRequest

router = APIRouter(prefix="/ventas", tags=[tags.INVENTARIO])


@router.get("", summary="Listar ventas")
async def listar_ventas(pg: PG):
    return lista(await pg.call_list("sp_ventas_listar"))


@router.get("/{id_compra}", summary="Consultar detalle de una venta")
async def consultar_detalle_venta(id_compra: int, pg: PG):
    items = await pg.call_json("sp_venta_detalle_consultar", [id_compra])
    return {"id_compra": id_compra, "items": items}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nueva venta (dispara triggers de stock)",
)
async def crear_venta(payload: VentaCrearRequest, pg: PG):
    items_json = [item.model_dump() for item in payload.items]
    row = await pg.call_out(
        "sp_compra_crear",
        [payload.id_metodo_pago, payload.numero_documento, payload.id_empleado, items_json],
        jsonb_indices={3},
    )
    return {
        "mensaje": "Venta registrada y stock descontado automáticamente mediante triggers.",
        "id_compra": row["p_id_compra"],
    }


@router.post("/{id_compra}/anular", summary="Anular venta y revertir inventario")
async def anular_venta(id_compra: int, pg: PG):
    await pg.call_void("sp_compra_anular", [id_compra])
    return {
        "mensaje": "Venta anulada e inventario devuelto automáticamente mediante trigger.",
        "id_compra": id_compra,
    }
