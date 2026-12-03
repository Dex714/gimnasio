import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import docs
from app.api.v1 import api_router
from app.core.config import get_settings
from app.db.mongo import MongoGateway
from app.db.postgres import PostgresGateway

logger = logging.getLogger("gimnasio.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    pg = PostgresGateway(settings)
    mongo = MongoGateway(settings)

    await pg.open()
    await mongo.open()

    app.state.pg = pg
    app.state.mongo = mongo

    if not settings.REQUIRE_AUTH:
        logger.warning(
            "REQUIRE_AUTH=false: todos los endpoints (incluida la creación de usuarios) "
            "son accesibles sin token. Actívalo antes de exponer la API."
        )
    if settings.jwt_secret_efimero:
        logger.warning(
            "JWT_SECRET no está definido: se usa un secreto temporal y los tokens "
            "dejarán de ser válidos al reiniciar la API."
        )

    try:
        yield
    finally:
        await pg.close()
        await mongo.close()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_TITLE,
        version=settings.APP_VERSION,
        description=(
            "API híbrida para gimnasio: PostgreSQL mediante procedimientos almacenados "
            "SECURITY DEFINER (usuario1 sin permisos directos sobre tablas) y MongoDB para "
            "ejercicios, rutinas y asistencias."
        ),
        # /docs lo sirve el portal visual propio (app/api/docs.py), no Swagger UI.
        docs_url=None,
        redoc_url="/redoc" if settings.ENABLE_DOCS else None,
        openapi_url="/openapi.json" if settings.ENABLE_DOCS else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    app.include_router(api_router)
    if settings.ENABLE_DOCS:
        app.include_router(docs.router)

    return app


app = create_app()
