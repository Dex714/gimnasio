from fastapi import APIRouter, status

from app.api.v1 import tags
from app.db.deps import PG
from app.schemas.membresias import PagoRegistrarRequest

router = APIRouter(prefix="/pagos", tags=[tags.MEMBRESIAS])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Registrar pago de membresía")
async def registrar_pago(payload: PagoRegistrarRequest, pg: PG):
    row = await pg.call_out(
        "sp_pago_registrar",
        [payload.id_membresia, payload.id_metodo_pago, payload.valor],
    )
    return {
        "mensaje": "Pago registrado correctamente mediante sp_pago_registrar.",
        "id_pago": row["p_id_pago"],
    }
