"""Control de entrada/salida: valida la membresía en PostgreSQL y registra en MongoDB."""

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, WriteError

from app.db.mongo import MongoGateway, serialize_mongo_doc
from app.db.postgres import PostgresGateway


async def registrar_entrada(
    id_membresia: int, pg: PostgresGateway, mongo: MongoGateway
) -> dict[str, Any]:
    if not await pg.call_scalar_function("fn_membresia_activa", [id_membresia]):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"La membresía ID {id_membresia} no existe o está inactiva en PostgreSQL.",
        )

    db = mongo.get_database()
    doc = {
        "id_membresia": id_membresia,
        "fecha_hora_entrada": datetime.now(timezone.utc),
        "fecha_hora_salida": None,
    }
    try:
        result = await db["asistencias"].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta membresía ya tiene una asistencia abierta sin registrar salida (idx_asistencia_abierta).",
        ) from exc
    except WriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error de esquema en MongoDB: {exc.details}",
        ) from exc

    creada = await db["asistencias"].find_one({"_id": result.inserted_id})
    return serialize_mongo_doc(creada)


async def registrar_salida(id_membresia: int, mongo: MongoGateway) -> dict[str, Any]:
    db = mongo.get_database()
    actualizada = await db["asistencias"].find_one_and_update(
        {"id_membresia": id_membresia, "fecha_hora_salida": None},
        {"$set": {"fecha_hora_salida": datetime.now(timezone.utc)}},
        return_document=ReturnDocument.AFTER,
    )
    if not actualizada:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe una asistencia abierta para la membresía ID {id_membresia}.",
        )
    return serialize_mongo_doc(actualizada)
