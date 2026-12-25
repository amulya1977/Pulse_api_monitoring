from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import LoginSession, User, now
from app.db.session import get_db
from app.services.auth import COOKIE, SESSION_SECONDS, create_session, dummy_hash, password_hasher, token_hash, verify_password


router = APIRouter(prefix="/auth", tags=["auth"])
DB = Annotated[Session, Depends(get_db)]
Token = Annotated[str | None, Cookie(alias=COOKIE, max_length=100)]


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def require_user(db: DB, token: Token = None):
    if token:
        user = db.scalar(
            select(User).join(LoginSession, LoginSession.user_id == User.id)
            .where(LoginSession.token_hash == token_hash(token), LoginSession.expires_at > now())
        )
        if user is not None:
            return user
    raise HTTPException(401, "Please sign in")


CurrentUser = Annotated[User, Depends(require_user)]


def user_view(user):
    return {"email": user.email, "status_slug": user.id, "demo_enabled": settings.demo_enabled}


def sign_in(db, user, response):
    token = create_session(db, user)
    response.set_cookie(
        COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
        secure=settings.cookie_secure, samesite="strict", path="/",
    )
    return user_view(user)


@router.post("/register", status_code=201)
def register(data: Credentials, response: Response, db: DB):
    if not settings.allow_registration:
        raise HTTPException(403, "Registration is closed")
    if len(data.password) < 12:
        raise HTTPException(422, "Use at least 12 characters for your password")
    user = User(email=data.email.lower(), password_hash=password_hasher.hash(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account already exists for this email") from None
    return sign_in(db, user, response)


@router.post("/login")
def login(data: Credentials, response: Response, db: DB):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if not verify_password(user.password_hash if user else dummy_hash, data.password) or user is None:
        raise HTTPException(401, "Email or password is incorrect")
    return sign_in(db, user, response)


@router.post("/logout", status_code=204)
def logout(response: Response, db: DB, token: Token = None):
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))
        db.commit()
    response.delete_cookie(COOKIE, secure=settings.cookie_secure, httponly=True, samesite="strict")


@router.get("/me")
def me(user: CurrentUser):
    return user_view(user)
