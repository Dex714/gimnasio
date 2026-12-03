from fastapi import APIRouter, status

from app.api.v1 import tags
from app.core.responses import lista
from app.db.deps import PG
from app.schemas.inventario import ProductoAjustarStockRequest, ProductoCrearRequest

router = APIRouter(prefix="/productos", tags=[tags.INVENTARIO])


@router.get("", summary="Listar productos")
async def listar_productos(pg: PG):
    return lista(await pg.call_list("sp_productos_listar"))


@router.get("/stock-bajo", summary="Consultar productos con stock bajo")
async def listar_productos_stock_bajo(pg: PG):
    return lista(await pg.call_table_function("fn_producto_stock_bajo"))


@router.post("", status_code=status.HTTP_201_CREATED, summary="Registrar producto")
async def crear_producto(payload: ProductoCrearRequest, pg: PG):
    row = await pg.call_out(
        "sp_producto_crear",
        [
            payload.nombre,
            payload.codigo,
            payload.stock_inicial,
            payload.stock_minimo,
            payload.precio_venta,
        ],
    )
    return {
        "mensaje": "Producto creado correctamente mediante sp_producto_crear.",
        "id_producto": row["p_id_producto"],
    }


@router.patch("/{id_producto}/stock", summary="Ajustar stock de producto")
async def ajustar_stock_producto(id_producto: int, payload: ProductoAjustarStockRequest, pg: PG):
    await pg.call_void("sp_producto_ajustar_stock", [id_producto, payload.cantidad])
    return {
        "mensaje": "Stock ajustado correctamente mediante sp_producto_ajustar_stock.",
        "id_producto": id_producto,
        "ajuste": payload.cantidad,
    }
