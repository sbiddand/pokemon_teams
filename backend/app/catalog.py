from fastapi import APIRouter, Query
from sqlalchemy import func, or_
from sqlmodel import select

from .db import Database
from .models import Pokemon

router = APIRouter(prefix="/api")


@router.get("/pokemon")
def list_pokemon(db: Database, q: str = Query("", max_length=80),
                 offset: int = Query(0, ge=0), limit: int = Query(24, ge=1, le=48)):
    matches = select(Pokemon)
    query = q.strip().lower()
    if query:
        by_number = [Pokemon.id == int(query)] if query.isdigit() else []
        matches = matches.where(or_(Pokemon.name.contains(query, autoescape=True), *by_number))
    total = db.exec(select(func.count()).select_from(matches.subquery())).one()
    items = db.exec(matches.order_by(Pokemon.id).offset(offset).limit(limit)).all()
    return {"items": items, "total": total, "offset": offset, "limit": limit}
