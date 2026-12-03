"""Clientes y empleados (comparten la estructura de datos personales)."""

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class PersonaBase(BaseModel):
    numero_documento: str = Field(..., min_length=1, max_length=20)
    id_tipo_documento: int = Field(..., gt=0)
    nombre1: str = Field(..., min_length=1, max_length=50)
    nombre2: Optional[str] = Field(default=None, max_length=50)
    apellido1: str = Field(..., min_length=1, max_length=50)
    apellido2: Optional[str] = Field(default=None, max_length=50)


class ClienteCrearRequest(PersonaBase):
    pass


class EmpleadoCrearRequest(PersonaBase):
    cargo: str = Field(..., min_length=1, max_length=60)
    salario: Decimal = Field(..., ge=0)
