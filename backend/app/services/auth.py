from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import delete

from app.db.models import LoginSession, now


COOKIE = "pulse_session"
SESSION_SECONDS = 7 * 24 * 60 * 60
password_hasher = PasswordHasher()
dummy_hash = password_hasher.hash(token_urlsafe())


def token_hash(token):
    return sha256(token.encode()).hexdigest()


def verify_password(hashed, password):
    try:
        return password_hasher.verify(hashed, password)
    except VerificationError:
        return False


def create_session(db, user):
    token = token_urlsafe(32)
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= now()))
    db.add(LoginSession(
        user_id=user.id, token_hash=token_hash(token),
        expires_at=now() + timedelta(seconds=SESSION_SECONDS),
    ))
    db.commit()
    return token
