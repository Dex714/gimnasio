"""Conector MongoDB (Motor) y utilidades de serialización."""

from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import Settings


class MongoGateway:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.client: AsyncIOMotorClient | None = None
        self.db: AsyncIOMotorDatabase | None = None

    async def open(self) -> None:
        self.client = AsyncIOMotorClient(
            self._settings.MONGO_URI,
            serverSelectionTimeoutMS=3000,
            connectTimeoutMS=3000,
        )
        self.db = self.client[self._settings.MONGO_DB]

    async def close(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None

    def get_database(self) -> AsyncIOMotorDatabase:
        if self.db is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="La conexión con MongoDB no está inicializada.",
            )
        return self.db


def parse_object_id(raw_id: str) -> ObjectId:
    if not ObjectId.is_valid(raw_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Identificador ObjectId inválido: '{raw_id}'.",
        )
    return ObjectId(raw_id)


def _serialize_value(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, dict):
        return serialize_mongo_doc(value)
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    return value


def serialize_mongo_doc(doc: dict[str, Any]) -> dict[str, Any]:
    """Convierte ObjectId a str (y `_id` a `id`) de forma recursiva."""
    return {
        ("id" if key == "_id" and isinstance(value, ObjectId) else key): _serialize_value(value)
        for key, value in doc.items()
    }


async def fetch_docs(cursor: Any, skip: int = 0, limit: int | None = None) -> list[dict[str, Any]]:
    """Consume un cursor de Motor aplicando paginación opcional y serializa los documentos."""
    if skip:
        cursor = cursor.skip(skip)
    if limit:
        cursor = cursor.limit(limit)
    return [serialize_mongo_doc(doc) async for doc in cursor]
