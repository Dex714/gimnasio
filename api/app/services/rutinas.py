"""Creación de rutinas: valida cliente/empleado en PostgreSQL y ejercicios en MongoDB."""

import asyncio
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from pymongo.errors import WriteError

from app.db.mongo import MongoGateway, parse_object_id, serialize_mongo_doc
from app.db.postgres import PostgresGateway
from app.schemas.mongo import RutinaCrearRequest


async def crear_rutina(
    payload: RutinaCrearRequest, pg: PostgresGateway, mongo: MongoGateway
) -> dict[str, Any]:
    # 1-2. Cliente y empleado activos en PostgreSQL (consultas en paralelo, una fila cada una)
    cliente_activo, empleado_activo = await asyncio.gather(
        pg.call_scalar_function("fn_cliente_existe", [payload.numero_documento]),
        pg.call_scalar_function("fn_empleado_activo", [payload.id_empleado]),
    )
    if not cliente_activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El cliente '{payload.numero_documento}' no existe o está inactivo en PostgreSQL.",
        )
    if not empleado_activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El empleado ID {payload.id_empleado} no existe o está inactivo en PostgreSQL.",
        )

    # 3. Todos los ejercicios en MongoDB con una sola consulta ($in)
    db = mongo.get_database()
    oids = [parse_object_id(item.id_ejercicio) for item in payload.ejercicios]
    existentes = {
        doc["_id"]
        async for doc in db["ejercicios"].find({"_id": {"$in": list(set(oids))}}, {"_id": 1})
    }
    for item, oid in zip(payload.ejercicios, oids):
        if oid not in existentes:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"El ejercicio '{item.id_ejercicio}' no existe en MongoDB.",
            )

    documento = {
        "nombre": payload.nombre,
        "numero_documento": payload.numero_documento,
        "id_empleado": payload.id_empleado,
        "ejercicios": [
            {
                "id_ejercicio": oid,
                "orden": item.orden,
                "series": item.series,
                "repeticiones": item.repeticiones,
                "carga_kg": float(item.carga_kg),
            }
            for item, oid in zip(payload.ejercicios, oids)
        ],
        "fecha_creacion": datetime.now(timezone.utc),
    }

    try:
        result = await db["rutinas"].insert_one(documento)
    except WriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error de esquema en MongoDB: {exc.details}",
        ) from exc

    # Se relee para devolver las fechas tal como las almacena MongoDB
    creada = await db["rutinas"].find_one({"_id": result.inserted_id})
    return serialize_mongo_doc(creada)
