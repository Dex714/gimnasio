"""Dependencias de FastAPI para acceder a los conectores de base de datos."""

from typing import Annotated

from fastapi import Depends, Request

from app.db.mongo import MongoGateway
from app.db.postgres import PostgresGateway


def get_pg(request: Request) -> PostgresGateway:
    return request.app.state.pg


def get_mongo(request: Request) -> MongoGateway:
    return request.app.state.mongo


# Alias para usar en los routers: `pg: PG`, `mongo: Mongo`
PG = Annotated[PostgresGateway, Depends(get_pg)]
Mongo = Annotated[MongoGateway, Depends(get_mongo)]
