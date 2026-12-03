"""Productos y ventas."""

from decimal import Decimal

from pydantic import BaseModel, Field


class ProductoCrearRequest(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    codigo: str = Field(..., min_length=1, max_length=30)
    stock_inicial: int = Field(..., ge=0)
    stock_minimo: int = Field(..., ge=0)
    precio_venta: Decimal = Field(..., ge=0)


class ProductoAjustarStockRequest(BaseModel):
    cantidad: int = Field(..., description="Positivo para ingresar stock, negativo para descontar")


class VentaItemRequest(BaseModel):
    id_producto: int = Field(..., gt=0)
    cantidad: int = Field(..., gt=0)


class VentaCrearRequest(BaseModel):
    id_metodo_pago: int = Field(..., gt=0)
    numero_documento: str = Field(..., min_length=1, max_length=20)
    id_empleado: int = Field(..., gt=0)
    items: list[VentaItemRequest] = Field(..., min_length=1)
