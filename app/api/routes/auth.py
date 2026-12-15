
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    require_roles,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.db.models import User
from app.db.session import get_db
from app.schemas import UserCreate, UserResponse
from app.services.audit_service import log_event


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

DUMMY_HASH = hash_password(
    "unused-placeholder-password"
)


@router.post("/login")
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    email = form.username.strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    password_hash = (
        user.password_hash if user else DUMMY_HASH
    )

    valid = verify_password(
        form.password,
        password_hash,
    )

    if not user or not valid or not user.is_active:
        log_event(db, "LOGIN_FAILED")
        db.commit()

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    token = create_access_token(user.id)

    log_event(
        db,
        "LOGIN_SUCCESS",
        user_id=user.id,
    )

    db.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def me(
    user: User = Depends(get_current_user),
):
    return user


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=201,
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("ADMIN")),
):
    email = str(payload.email).lower()

    existing = db.scalar(
        select(User).where(User.email == email)
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    user = User(
        email=email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
        department=payload.department,
    )

    db.add(user)

    try:
        db.flush()

        log_event(
            db,
            "USER_CREATED",
            user_id=admin.id,
            resource_id=user.id,
        )

        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="User already exists",
        )

    return user

@router.get("/users", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("ADMIN")),
):
    return db.scalars(
        select(User).order_by(User.full_name)
    ).all()