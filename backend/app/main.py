import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import SQLModel, text

from .db import get_db, make_engine
from .identity import router as identity_router
from .catalog import Catalog, UpstreamUnavailable, router as catalog_router
from .teams import router as teams_router
from .matchups import router as matchups_router


def create_app(database_url: str | None = None, *, secure_cookie: bool | None = None):
    engine = make_engine(database_url or os.getenv("DATABASE_URL", "sqlite:///./data/pokemon.db"))

    @asynccontextmanager
    async def lifespan(app):
        SQLModel.metadata.create_all(engine)
        yield
        app.state.catalog.close()
        engine.dispose()

    app = FastAPI(title="Pokémon Team Builder", lifespan=lifespan)
    app.state.engine = engine
    app.state.catalog = Catalog(engine)
    app.state.secure_cookie = secure_cookie if secure_cookie is not None else os.getenv("COOKIE_SECURE") == "1"
    app.include_router(identity_router)
    app.include_router(catalog_router)
    app.include_router(teams_router)
    app.include_router(matchups_router)

    @app.exception_handler(UpstreamUnavailable)
    async def upstream_error(request: Request, error: UpstreamUnavailable):
        return JSONResponse(status_code=502, content={"detail": str(error)})

    @app.get("/api/health")
    def health(db=Depends(get_db)):
        db.exec(text("SELECT 1"))
        return {"status": "ok"}

    frontend = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend.is_dir():
        app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    return app


app = create_app()
