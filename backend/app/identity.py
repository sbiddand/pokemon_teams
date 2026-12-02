import hashlib
import re
import secrets
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .db import get_db
from .models import DemoSession, Profile

router = APIRouter(prefix="/api")
Database = Annotated[Session, Depends(get_db)]
COOKIE = "pokemon_session"
SESSION_SECONDS = 7 * 24 * 60 * 60


class UsernameInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str

    @field_validator("username")
    @classmethod
    def normalize(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{3,24}", value):
            raise ValueError("Use 3–24 letters, numbers, or underscores.")
        return value


class ProfileView(BaseModel):
    id: str
    username: str


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_profile(request: Request, db: Database) -> Profile:
    token = request.cookies.get(COOKIE, "")
    session = db.get(DemoSession, token_hash(token)) if token else None
    if session is None or session.expires_at <= int(time.time()):
        raise HTTPException(401, "Enter a trainer name to continue.")
    profile = db.get(Profile, session.profile_id)
    if profile is None:
        raise HTTPException(401, "Profile no longer exists.")
    return profile


CurrentProfile = Annotated[Profile, Depends(current_profile)]


@router.post("/session", response_model=ProfileView)
def enter_profile(data: UsernameInput, request: Request, response: Response, db: Database):
    profile = db.exec(select(Profile).where(Profile.username == data.username)).first()
    if profile is None:
        profile = Profile(username=data.username)
        db.add(profile)
        try:
            db.commit()
        except IntegrityError:
            # Two browsers may first enter the same username concurrently.
            db.rollback()
            profile = db.exec(select(Profile).where(Profile.username == data.username)).one()
        db.refresh(profile)
    old_token = request.cookies.get(COOKIE)
    old_session = db.get(DemoSession, token_hash(old_token)) if old_token else None
    if old_session:
        db.delete(old_session)
    token = secrets.token_urlsafe(32)
    db.add(DemoSession(token_hash=token_hash(token), profile_id=profile.id,
                       expires_at=int(time.time()) + SESSION_SECONDS))
    db.commit()
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
                        secure=request.app.state.secure_cookie, samesite="lax", path="/")
    return profile


@router.get("/me", response_model=ProfileView)
def me(profile: CurrentProfile):
    return profile


@router.delete("/session", status_code=204)
def leave_profile(request: Request, response: Response, db: Database):
    token = request.cookies.get(COOKIE)
    session = db.get(DemoSession, token_hash(token)) if token else None
    if session:
        db.delete(session)
        db.commit()
    response.delete_cookie(COOKIE, path="/")
