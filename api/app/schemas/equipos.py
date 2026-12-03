from datetime import date
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, Field


class EquipoCrearRequest(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    marca: Optional[str] = Field(default=None, max_length=60)
    fecha_adquisicion: Optional[date] = None
    id_area: int = Field(..., gt=0)


class MantenimientoCrearRequest(BaseModel):
    id_equipo: int = Field(..., gt=0)
    id_empleado: int = Field(..., gt=0)
    fecha_mantenimiento: date
    tipo_mantenimiento: Literal["preventivo", "correctivo"]
    descripcion: Optional[str] = None
    costo: Decimal = Field(default=Decimal("0.00"), ge=0)
    estado: Literal["programado", "en_proceso", "finalizado"] = "programado"
