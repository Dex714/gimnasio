from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1 import tags
from app.core.config import Settings, get_settings
from app.core.security import (
    create_access_token,
    hash_password_async,
    require_admin,
    verify_password_async,
)
from app.db.deps import PG
from app.schemas.auth import LoginRequest, UsuarioCrearRequest

router = APIRouter(prefix="/auth", tags=[tags.AUTH])


@router.post("/login", summary="Iniciar sesión con usuario y contraseña (requiere sql/complemento_api.sql)")
async def login(
    payload: LoginRequest,
    pg: PG,
    settings: Settings = Depends(get_settings),
):
    user = await pg.call_json("sp_usuario_obtener_por_nombre", [payload.nombre_usuario])
    if not user or user.get("estado") != "activo":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas o usuario inactivo.",
        )

    if not await verify_password_async(payload.contrasena, user["contrasena_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    token = create_access_token(
        subject=user["nombre_usuario"],
        role=user["rol"],
        employee_id=user["id_empleado"],
        settings=settings,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "usuario": {
            "id_usuario": user["id_usuario"],
            "nombre_usuario": user["nombre_usuario"],
            "rol": user["rol"],
            "id_empleado": user["id_empleado"],
        },
    }


@router.post(
    "/usuarios",
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario con hash bcrypt (requiere sql/complemento_api.sql)",
    dependencies=[Depends(require_admin)],
)
async def crear_usuario(payload: UsuarioCrearRequest, pg: PG):
    hashed = await hash_password_async(payload.contrasena)
    row = await pg.call_out(
        "sp_usuario_crear",
        [payload.nombre_usuario, hashed, payload.rol, payload.id_empleado],
    )
    return {
        "mensaje": "Usuario creado con hash bcrypt.",
        "id_usuario": row["p_id_usuario"],
    }
