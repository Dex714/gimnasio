"""Configuración de la aplicación (variables de entorno / archivo .env)."""

import secrets
from functools import lru_cache
from pathlib import Path

from psycopg.conninfo import make_conninfo
from pydantic import PrivateAttr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# python_api/  (se resuelve desde este archivo, no desde el directorio de trabajo)
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # El último archivo de la lista tiene prioridad (mismo orden que antes).
        env_file=(BASE_DIR / ".env", BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_TITLE: str = "Gimnasio Hybrid API"
    APP_VERSION: str = "1.0.0"
    # Si es False se desactivan /docs, /redoc y /openapi.json (recomendado en producción).
    ENABLE_DOCS: bool = True

    # PostgreSQL (usuario1: únicamente EXECUTE sobre procedimientos/funciones SECURITY DEFINER)
    PG_HOST: str = "localhost"
    PG_PORT: int = 5432
    PG_DB: str = "gimnasio"
    PG_USER: str = "usuario1"
    PG_PASSWORD: str = ""
    PG_MIN_POOL: int = 2
    PG_MAX_POOL: int = 10

    # MongoDB
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB: str = "gimnasio"

    # Seguridad
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    REQUIRE_AUTH: bool = False

    _jwt_secret_efimero: bool = PrivateAttr(default=False)

    @model_validator(mode="after")
    def _validar_secreto_jwt(self) -> "Settings":
        if self.REQUIRE_AUTH and len(self.JWT_SECRET) < 32:
            raise ValueError(
                "JWT_SECRET es obligatorio (mínimo 32 caracteres) cuando REQUIRE_AUTH=true."
            )
        return self

    def model_post_init(self, __context: object) -> None:
        if not self.JWT_SECRET:
            # Secreto temporal: los tokens dejan de valer al reiniciar la API.
            self.JWT_SECRET = secrets.token_urlsafe(32)
            self._jwt_secret_efimero = True

    @property
    def jwt_secret_efimero(self) -> bool:
        return self._jwt_secret_efimero

    @property
    def pg_conninfo(self) -> str:
        # make_conninfo escapa correctamente espacios y caracteres especiales.
        return make_conninfo(
            host=self.PG_HOST,
            port=self.PG_PORT,
            dbname=self.PG_DB,
            user=self.PG_USER,
            password=self.PG_PASSWORD,
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
