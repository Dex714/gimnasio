from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    nombre_usuario: str = Field(..., min_length=1, max_length=40)
    contrasena: str = Field(..., min_length=1)


class UsuarioCrearRequest(BaseModel):
    nombre_usuario: str = Field(..., min_length=3, max_length=40)
    contrasena: str = Field(..., min_length=8)
    rol: Literal["administrador", "empleado"] = "empleado"
    id_empleado: int = Field(..., gt=0)
