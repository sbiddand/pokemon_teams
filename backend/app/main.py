import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlmodel import SQLModel, select

from .alerts import router as alerts_router
from .catalog import router as catalog_router
from .db import DEFAULT_DATABASE_URL, Database, make_engine
from .identity import router as identity_router
from .matchups import router as matchups_router
from .models import Pokemon
from .teams import router as teams_router

FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app(database_url: str | None = None, *, secure_cookie: bool | None = None) -> FastAPI:
    """Build the app. Serve it with: uvicorn --factory app.main:create_app"""
    engine = make_engine(database_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))

    @asynccontextmanager
    async def lifespan(app):
        SQLModel.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Pokémon Team Builder", lifespan=lifespan)
    app.state.engine = engine
    app.state.secure_cookie = os.getenv("COOKIE_SECURE") == "1" if secure_cookie is None else secure_cookie
    for router in (identity_router, catalog_router, teams_router, alerts_router, matchups_router):
        app.include_router(router)

    @app.get("/api/health")
    def health(db: Database):
        # A count of 0 means the catalogue has not been synced yet.
        return {"status": "ok", "pokemon": db.exec(select(func.count()).select_from(Pokemon)).one()}

    if FRONTEND.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
    return app
