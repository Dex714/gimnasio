import asyncio

from fastapi import APIRouter, Depends

from app.api.v1 import tags
from app.core.config import Settings, get_settings
from app.db.deps import PG, Mongo

router = APIRouter(prefix="/health", tags=[tags.SISTEMA])


@router.get("", summary="Verificar conectividad de PostgreSQL y MongoDB")
async def healthcheck(pg: PG, mongo: Mongo, settings: Settings = Depends(get_settings)):
    async def comprobar_pg() -> tuple[bool, str]:
        try:
            await pg.call_scalar_function("fn_cliente_existe", ["__healthcheck__"])
            return True, "Conectado"
        except Exception as exc:
            return False, getattr(exc, "detail", None) or "No se pudo conectar con PostgreSQL"

    async def comprobar_mongo() -> tuple[bool, str]:
        try:
            await mongo.get_database().command("ping")
            return True, "Conectado"
        except Exception:
            return False, "No se pudo conectar con MongoDB"

    (pg_ok, pg_detalle), (mongo_ok, mongo_detalle) = await asyncio.gather(
        comprobar_pg(), comprobar_mongo()
    )

    return {
        "estado": "operativo" if (pg_ok and mongo_ok) else "degradado",
        "postgresql_sp_ok": pg_ok,
        "postgresql_detalle": pg_detalle,
        "mongodb_ok": mongo_ok,
        "mongodb_detalle": mongo_detalle,
        "usuario_postgres": settings.PG_USER,
        "base_mongo": settings.MONGO_DB,
    }
