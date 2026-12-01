import os
from dataclasses import dataclass
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-elearning-jwt-key-change-in-prod")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class TokenUser:
    id: int
    username: str
    email: str
    user_type: str
    level: Optional[str]
    full_name: str


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> TokenUser:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise")
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return TokenUser(
            id=int(payload["sub"]),
            username=payload.get("username", ""),
            email=payload.get("email", ""),
            user_type=payload.get("user_type", "STUDENT"),
            level=payload.get("level"),
            full_name=payload.get("full_name", payload.get("username", "")),
        )
    except (JWTError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalide ou expiré")


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[TokenUser]:
    if not credentials:
        return None
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return TokenUser(
            id=int(payload["sub"]),
            username=payload.get("username", ""),
            email=payload.get("email", ""),
            user_type=payload.get("user_type", "STUDENT"),
            level=payload.get("level"),
            full_name=payload.get("full_name", payload.get("username", "")),
        )
    except Exception:
        return None


def require_teacher_or_admin(user: TokenUser = Depends(get_current_user)) -> TokenUser:
    if user.user_type not in ("TEACHER", "ADMIN"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès réservé aux enseignants/admins")
    return user


def require_admin(user: TokenUser = Depends(get_current_user)) -> TokenUser:
    if user.user_type != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès réservé aux administrateurs")
    return user
