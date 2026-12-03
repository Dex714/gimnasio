"""
Conector PostgreSQL de mínimo privilegio.

REGLA DE ARQUITECTURA DE SEGURIDAD:
Este módulo NO contiene consultas SQL directas contra tablas (ni SELECT, INSERT,
UPDATE o DELETE). El usuario de conexión (usuario1) carece de permisos sobre
tablas y secuencias; toda interacción se realiza únicamente mediante:
  - CALL public.sp_<procedimiento>(...)
  - SELECT public.fn_<funcion>(...)
y solo para los nombres incluidos en las listas blancas de este archivo.
"""

import json
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

import psycopg
from fastapi import HTTPException, status
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool, PoolTimeout

from app.core.config import Settings

# Lista blanca estricta de procedimientos y funciones permitidos
ALLOWED_PROCEDURES: frozenset[str] = frozenset(
    {
        "sp_cliente_crear",
        "sp_clientes_listar",
        "sp_cliente_consultar",
        "sp_empleado_crear",
        "sp_empleados_listar",
        "sp_membresia_crear",
        "sp_membresias_listar",
        "sp_pago_registrar",
        "sp_pagos_membresia_listar",
        "sp_planes_listar",
        "sp_clase_crear",
        "sp_clases_listar",
        "sp_clase_inscribir_cliente",
        "sp_clase_inscritos_listar",
        "sp_areas_listar",
        "sp_equipo_crear",
        "sp_equipos_listar",
        "sp_mantenimiento_crear",
        "sp_mantenimientos_listar",
        "sp_producto_crear",
        "sp_productos_listar",
        "sp_producto_ajustar_stock",
        "sp_compra_crear",
        "sp_compra_anular",
        "sp_ventas_listar",
        "sp_venta_detalle_consultar",
        # Complemento de autenticación y catálogos (incluido en el script de PostgreSQL)
        "sp_tipos_documento_listar",
        "sp_metodos_pago_listar",
        "sp_usuario_obtener_por_nombre",
        "sp_usuario_crear",
    }
)

ALLOWED_FUNCTIONS: frozenset[str] = frozenset(
    {
        "fn_cliente_existe",
        "fn_producto_stock_bajo",
        "fn_cliente_tiene_derecho_rutina",
        # Requieren ejecutar sql/optimizacion_api.sql
        "fn_empleado_activo",
        "fn_membresia_activa",
    }
)


def translate_pg_error(exc: psycopg.Error) -> HTTPException:
    """Convierte un error de PostgreSQL en la respuesta HTTP adecuada."""
    diag_message = exc.diag.message_primary if exc.diag else None
    clean_msg = diag_message or "Error al ejecutar la operación en PostgreSQL."

    if isinstance(exc, psycopg.errors.RaiseException):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=clean_msg)
    if isinstance(exc, psycopg.errors.UniqueViolation):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=clean_msg)
    if isinstance(exc, psycopg.errors.ForeignKeyViolation):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=clean_msg)
    if isinstance(exc, (psycopg.errors.CheckViolation, psycopg.errors.DataError)):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=clean_msg)
    if isinstance(exc, psycopg.errors.InsufficientPrivilege):
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permiso insuficiente para ejecutar el procedimiento almacenado.",
        )
    if isinstance(exc, psycopg.errors.UndefinedFunction):
        return HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Procedimiento o función no encontrado en PostgreSQL. Verifica la migración SQL.",
        )
    if isinstance(exc, psycopg.OperationalError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo comunicar con PostgreSQL.",
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Error interno al comunicarse con PostgreSQL.",
    )


class PostgresGateway:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.pool: AsyncConnectionPool | None = None

    async def open(self) -> None:
        self.pool = AsyncConnectionPool(
            conninfo=self._settings.pg_conninfo,
            min_size=self._settings.PG_MIN_POOL,
            max_size=self._settings.PG_MAX_POOL,
            kwargs={"row_factory": dict_row, "connect_timeout": 3},
            open=False,
        )
        await self.pool.open(wait=False)

    async def close(self) -> None:
        if self.pool is not None:
            await self.pool.close()
            self.pool = None

    @asynccontextmanager
    async def connection(self) -> AsyncIterator[psycopg.AsyncConnection[dict[str, Any]]]:
        """Conexión del pool. Confirma (commit) al salir sin error y revierte si falla."""
        if self.pool is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="El pool de conexiones PostgreSQL no está inicializado.",
            )
        try:
            async with self.pool.connection(timeout=4.0) as conn:
                yield conn
        except PoolTimeout as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No hay conexiones disponibles con PostgreSQL. Intenta de nuevo.",
            ) from exc

    # ------------------------------------------------------------------
    # Procedimientos almacenados (CALL)
    # ------------------------------------------------------------------
    async def call_procedure(
        self,
        proc_name: str,
        params: list[Any] | None = None,
        has_out_param: bool = False,
        jsonb_indices: set[int] | None = None,
    ) -> dict[str, Any] | None:
        """Ejecuta CALL public.<proc>(...). Con has_out_param devuelve la fila OUT."""
        if proc_name not in ALLOWED_PROCEDURES:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Procedimiento no autorizado.",
            )

        jsonb_set = jsonb_indices or set()
        placeholders: list[str] = []
        bound_values: list[Any] = []

        for idx, value in enumerate(params or []):
            if idx in jsonb_set:
                placeholders.append("%s::jsonb")
                bound_values.append(json.dumps(value))
            else:
                placeholders.append("%s")
                bound_values.append(value)

        if has_out_param:
            placeholders.append("NULL")

        call_stmt = f"CALL public.{proc_name}({', '.join(placeholders)})"

        try:
            async with self.connection() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(call_stmt, bound_values)
                    return await cur.fetchone() if has_out_param else None
        except psycopg.Error as exc:
            raise translate_pg_error(exc) from exc

    async def call_void(self, proc_name: str, params: list[Any] | None = None) -> None:
        """Procedimiento sin parámetros OUT."""
        await self.call_procedure(proc_name, params, has_out_param=False)

    async def call_out(
        self,
        proc_name: str,
        params: list[Any] | None = None,
        jsonb_indices: set[int] | None = None,
    ) -> dict[str, Any]:
        """Procedimiento con parámetro(s) OUT: devuelve {nombre_out: valor}."""
        row = await self.call_procedure(
            proc_name, params, has_out_param=True, jsonb_indices=jsonb_indices
        )
        return row or {}

    async def call_json(self, proc_name: str, params: list[Any] | None = None) -> Any:
        """Procedimiento que devuelve JSONB en el OUT `p_resultado` (None si no hay fila)."""
        row = await self.call_out(proc_name, params)
        return row.get("p_resultado")

    async def call_list(self, proc_name: str, params: list[Any] | None = None) -> list[Any]:
        """Como call_json pero siempre devuelve una lista (vacía si no hay datos)."""
        return await self.call_json(proc_name, params) or []

    # ------------------------------------------------------------------
    # Funciones (SELECT)
    # ------------------------------------------------------------------
    async def call_scalar_function(self, fn_name: str, params: list[Any] | None = None) -> Any:
        self._check_function(fn_name)
        placeholders = ", ".join(["%s"] * len(params or []))
        stmt = f"SELECT public.{fn_name}({placeholders}) AS valor"

        try:
            async with self.connection() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(stmt, params or [])
                    row = await cur.fetchone()
                    return row["valor"] if row else None
        except psycopg.Error as exc:
            raise translate_pg_error(exc) from exc

    async def call_table_function(
        self, fn_name: str, params: list[Any] | None = None
    ) -> list[dict[str, Any]]:
        self._check_function(fn_name)
        placeholders = ", ".join(["%s"] * len(params or []))
        stmt = f"SELECT * FROM public.{fn_name}({placeholders})"

        try:
            async with self.connection() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(stmt, params or [])
                    return list(await cur.fetchall())
        except psycopg.Error as exc:
            raise translate_pg_error(exc) from exc

    @staticmethod
    def _check_function(fn_name: str) -> None:
        if fn_name not in ALLOWED_FUNCTIONS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Función no autorizada.",
            )
