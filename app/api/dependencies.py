
import jwt

from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.models import User
from app.db.session import get_db


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    error = HTTPException(
        status_code=401,
        detail="Invalid or expired credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
    except jwt.InvalidTokenError:
        raise error

    user = db.get(User, payload["sub"])

    if not user or not user.is_active:
        raise error

    return user


def require_roles(*roles):
    def dependency(
        user: User = Depends(get_current_user),
    ):
        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions",
            )

        return user

    return dependency


def get_vector_store(request: Request):
    return request.app.state.vector_store


def get_pipeline_lock(request: Request):
    return request.app.state.pipeline_lock
