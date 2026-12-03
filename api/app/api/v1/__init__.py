"""Router raíz de la versión 1 de la API (prefijo /api/v1)."""

from fastapi import APIRouter, Depends

from app.api.v1 import (
    areas,
    asistencias,
    auth,
    catalogos,
    clases,
    clientes,
    ejercicios,
    empleados,
    equipos,
    health,
    mantenimientos,
    membresias,
    pagos,
    planes,
    productos,
    rutinas,
    ventas,
)
from app.core.security import get_current_user_optional

api_router = APIRouter(prefix="/api/v1")

# Públicos: healthcheck y auth (login es público; crear usuarios exige admin por su cuenta).
api_router.include_router(health.router)
api_router.include_router(auth.router)

# Protegidos: con REQUIRE_AUTH=true exigen un token Bearer válido.
protegido = APIRouter(dependencies=[Depends(get_current_user_optional)])
for _router in (
    catalogos.router,
    clientes.router,
    empleados.router,
    planes.router,
    membresias.router,
    pagos.router,
    productos.router,
    ventas.router,
    clases.router,
    areas.router,
    equipos.router,
    mantenimientos.router,
    ejercicios.router,
    rutinas.router,
    asistencias.router,
):
    protegido.include_router(_router)

api_router.include_router(protegido)
