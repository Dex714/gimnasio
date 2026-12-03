"""Hash de contraseñas, JWT y dependencias de autenticación/autorización."""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings

bearer_scheme = HTTPBearer(auto_error=False)

ROL_ADMIN = "administrador"


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        return False


# bcrypt es CPU-intensivo (~250 ms con rounds=12): se ejecuta en un hilo para no
# bloquear el event loop mientras otras peticiones esperan.
async def hash_password_async(plain_password: str) -> str:
    return await asyncio.to_thread(hash_password, plain_password)


async def verify_password_async(plain_password: str, password_hash: str) -> bool:
    return await asyncio.to_thread(verify_password, plain_password, password_hash)


def create_access_token(subject: str, role: str, employee_id: int, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "rol": role,
        "id_empleado": employee_id,
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def get_current_user_optional(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Optional[dict[str, Any]]:
    """Devuelve el payload del token. Sin token: None, salvo que REQUIRE_AUTH=true (401)."""
    if credentials is None:
        if settings.REQUIRE_AUTH:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Se requiere token Bearer para acceder a este recurso.",
            )
        return None

    try:
        return jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de sesión inválido o expirado.",
        ) from exc


def require_admin(
    user: Annotated[Optional[dict[str, Any]], Depends(get_current_user_optional)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Optional[dict[str, Any]]:
    """Exige rol administrador cuando REQUIRE_AUTH=true.

    Con REQUIRE_AUTH=false se permite el acceso (modo desarrollo / creación del
    primer administrador); la API registra una advertencia al arrancar.
    """
    if not settings.REQUIRE_AUTH:
        return user
    if not user or user.get("rol") != ROL_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta operación requiere rol de administrador.",
        )
    return user
