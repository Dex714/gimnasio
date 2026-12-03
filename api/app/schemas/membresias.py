from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class MembresiaCrearRequest(BaseModel):
    numero_documento: str = Field(..., min_length=1, max_length=20)
    id_plan: int = Field(..., gt=0)
    fecha_inicio: date


class PagoRegistrarRequest(BaseModel):
    id_membresia: int = Field(..., gt=0)
    id_metodo_pago: int = Field(..., gt=0)
    valor: Decimal = Field(..., gt=0)
