import time

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.identity import COOKIE
from app.main import create_app
from app.models import DemoSession


def test_profile_and_session_survive_restart(database_url):
    with TestClient(create_app(database_url)) as first:
        assert first.get("/api/health").json() == {"status": "ok", "pokemon": 0}
        response = first.post("/api/session", json={"username": " Ash "})
        profile = response.json()
        cookie = first.cookies.get(COOKIE)
        assert profile["username"] == "ash"
        assert "HttpOnly" in response.headers["set-cookie"]
    with TestClient(create_app(database_url)) as second:
        second.cookies.set(COOKIE, cookie)
        assert second.get("/api/me").json() == profile
        assert second.post("/api/session", json={"username": "ASH"}).json() == profile


@pytest.mark.parametrize("name", ["", "ab", "a" * 25, "ash ketchum", "<script>", "ééé"])
def test_invalid_username(client, name):
    assert client.post("/api/session", json={"username": name}).status_code == 422


def test_logout_revokes_session_but_preserves_profile(trainer):
    profile = trainer.get("/api/me").json()
    token = trainer.cookies.get(COOKIE)
    assert trainer.delete("/api/session").status_code == 204
    trainer.cookies.set(COOKIE, token)
    assert trainer.get("/api/me").status_code == 401
    assert trainer.post("/api/session", json={"username": "ash"}).json() == profile


def test_expired_session_rejected(trainer):
    with Session(trainer.app.state.engine) as db:
        session = db.exec(select(DemoSession)).one()
        session.expires_at = int(time.time()) - 1
        db.add(session)
        db.commit()
    assert trainer.get("/api/me").status_code == 401
    # Entering again replaces the expired session instead of accumulating rows.
    assert trainer.post("/api/session", json={"username": "ash"}).status_code == 200
    with Session(trainer.app.state.engine) as db:
        assert len(db.exec(select(DemoSession)).all()) == 1


def test_missing_session_rejected(client):
    assert client.get("/api/me").status_code == 401
