from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status
from pymongo import ReturnDocument
from pymongo.errors import WriteError

from app.api.pagination import Paginacion
from app.api.v1 import tags
from app.db.deps import Mongo
from app.db.mongo import fetch_docs, parse_object_id, serialize_mongo_doc
from app.schemas.mongo import EjercicioActualizarRequest, EjercicioCrearRequest

router = APIRouter(prefix="/ejercicios", tags=[tags.MONGO])

_NO_ENCONTRADO = "Ejercicio no encontrado."


@router.get("", summary="Listar ejercicios en MongoDB")
async def listar_ejercicios(
    mongo: Mongo,
    page: Paginacion,
    grupo_muscular: Optional[str] = Query(default=None, description="Filtrar por grupo muscular"),
):
    filtro = {"grupo_muscular": grupo_muscular} if grupo_muscular else {}
    cursor = mongo.get_database()["ejercicios"].find(filtro).sort("nombre", 1)
    docs = await fetch_docs(cursor, page.skip, page.limit)
    return {"total": len(docs), "data": docs}


@router.get("/{id_ejercicio}", summary="Consultar un ejercicio por ObjectId")
async def obtener_ejercicio(id_ejercicio: str, mongo: Mongo):
    oid = parse_object_id(id_ejercicio)
    doc = await mongo.get_database()["ejercicios"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=_NO_ENCONTRADO)
    return {"data": serialize_mongo_doc(doc)}


@router.post("", status_code=status.HTTP_201_CREATED, summary="Crear ejercicio")
async def crear_ejercicio(payload: EjercicioCrearRequest, mongo: Mongo):
    doc = payload.model_dump()
    try:
        result = await mongo.get_database()["ejercicios"].insert_one(doc)
    except WriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"El documento no cumple la validación de esquema en MongoDB: {exc.details}",
        ) from exc
    # No hace falta releer: el ejercicio no contiene fechas ni campos que MongoDB transforme.
    creado = {"_id": result.inserted_id, **doc}
    return {"mensaje": "Ejercicio creado.", "data": serialize_mongo_doc(creado)}


@router.patch("/{id_ejercicio}", summary="Actualizar ejercicio")
async def actualizar_ejercicio(id_ejercicio: str, payload: EjercicioActualizarRequest, mongo: Mongo):
    oid = parse_object_id(id_ejercicio)
    cambios = payload.model_dump(exclude_none=True)
    if not cambios:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes enviar al menos un campo para actualizar.",
        )
    try:
        actualizado = await mongo.get_database()["ejercicios"].find_one_and_update(
            {"_id": oid},
            {"$set": cambios},
            return_document=ReturnDocument.AFTER,
        )
    except WriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error de validación en MongoDB: {exc.details}",
        ) from exc
    if not actualizado:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=_NO_ENCONTRADO)
    return {"mensaje": "Ejercicio actualizado.", "data": serialize_mongo_doc(actualizado)}


@router.delete("/{id_ejercicio}", summary="Eliminar ejercicio")
async def eliminar_ejercicio(id_ejercicio: str, mongo: Mongo):
    oid = parse_object_id(id_ejercicio)
    res = await mongo.get_database()["ejercicios"].delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=_NO_ENCONTRADO)
    return {"mensaje": "Ejercicio eliminado.", "id": id_ejercicio}
