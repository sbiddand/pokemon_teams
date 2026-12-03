import httpx
import pytest
from sqlmodel import Session, select

from app.models import Pokemon
from app.sync import sync
from tests.fakes import ROSTER, mock_client


def rows(engine):
    with Session(engine) as db:
        return {pokemon.id: pokemon for pokemon in db.exec(select(Pokemon)).all()}


def test_sync_reads_every_page_and_normalizes(client):
    requests = []
    assert sync(client.app.state.engine, mock_client(requests)).failed == []
    assert sum("offset=" in url for url in requests) == 2  # Followed both `next` links.
    saved = rows(client.app.state.engine)
    assert set(saved) == set(ROSTER)
    assert saved[1].types == ["grass", "poison"]
    assert list(saved[1].stats) == ["hp", "attack", "defense", "special-attack", "special-defense", "speed"]
    assert saved[10034].species_id == 6


def test_failed_details_keep_their_previous_rows(client):
    changed = {**ROSTER, 25: ("pikachu", ["electric"], 90, 25), 6: ("charizard", ["fire"], 1, 6)}
    assert sync(client.app.state.engine, mock_client(roster=changed, failing={6})).failed == [6]
    saved = rows(client.app.state.engine)
    assert saved[25].stats["speed"] == 90
    assert saved[6].types == ["fire", "flying"]


def test_unreadable_index_writes_nothing(client):
    before = rows(client.app.state.engine)
    broken = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(503)),
                          base_url="https://pokeapi.co/api/v2/")
    with pytest.raises(httpx.HTTPStatusError):
        sync(client.app.state.engine, broken)
    assert rows(client.app.state.engine).keys() == before.keys()


def test_sync_cli_reports_actual_values_and_partial_failure(client, database_url, monkeypatch, capsys):
    import app.sync as module
    upstream = mock_client(overrides={25: {'stats.speed': 90}})
    monkeypatch.setenv('DATABASE_URL', database_url)
    monkeypatch.setattr(module.httpx, 'Client', lambda **kwargs: upstream)
    assert module.main(['--pokemon', 'pikachu', 'unknown']) == 1
    output = capsys.readouterr().out
    assert 'Pokémon fetched: 1; Pokémon changed: 1; events recorded: 1' in output
    assert "['unknown']" in output
    assert 'pikachu stats.speed: 55 → 90' in output
