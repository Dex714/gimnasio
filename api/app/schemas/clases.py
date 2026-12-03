from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ClaseCrearRequest(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=80)
    fecha_hora_inicio: datetime
    fecha_hora_fin: datetime
    capacidad_maxima: int = Field(..., gt=0)
    descripcion: Optional[str] = None
    id_empleado: int = Field(..., gt=0)


class ClaseInscribirRequest(BaseModel):
    numero_documento: str = Field(..., min_length=1, max_length=20)
