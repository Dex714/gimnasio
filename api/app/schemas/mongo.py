"""Documentos de MongoDB: ejercicios, rutinas y asistencias."""

from typing import Optional, Union

from pydantic import BaseModel, Field


class EjercicioCrearRequest(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    descripcion: str = Field(..., min_length=1)
    grupo_muscular: list[str] = Field(..., min_length=1)
    imagenes: list[str] = Field(default_factory=list)
    instrucciones: list[str] = Field(default_factory=list)


class EjercicioActualizarRequest(BaseModel):
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=120)
    descripcion: Optional[str] = Field(default=None, min_length=1)
    grupo_muscular: Optional[list[str]] = None
    imagenes: Optional[list[str]] = None
    instrucciones: Optional[list[str]] = None


class RutinaEjercicioItem(BaseModel):
    id_ejercicio: str = Field(..., min_length=24, max_length=24)
    orden: int = Field(..., ge=1)
    series: int = Field(..., ge=1)
    repeticiones: Union[int, str]
    carga_kg: float = Field(..., ge=0)


class RutinaCrearRequest(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    numero_documento: str = Field(..., min_length=1, max_length=20)
    id_empleado: int = Field(..., gt=0)
    ejercicios: list[RutinaEjercicioItem] = Field(..., min_length=1)


class _AsistenciaBase(BaseModel):
    id_membresia: int = Field(..., gt=0)


class AsistenciaEntradaRequest(_AsistenciaBase):
    pass


class AsistenciaSalidaRequest(_AsistenciaBase):
    pass
