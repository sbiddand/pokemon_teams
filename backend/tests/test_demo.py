import pytest
from sqlmodel import Session, select

from app.demo import rewind
from app.models import ChangeEvent, Pokemon
from app.sync import sync
from tests.fakes import mock_client


def test_rewind_several_stats_then_normal_sync_restores_them(client):
    engine = client.app.state.engine
    result = rewind(engine, ['pikachu:speed=80', 'squirtle:attack=40', 'pikachu:hp=42'])
    assert len(result) == 3
    with Session(engine) as db:
        assert db.get(Pokemon, 25).stats['speed'] == 80
        assert db.get(Pokemon, 25).stats['hp'] == 42
        assert db.exec(select(ChangeEvent)).all() == []
    restored = sync(engine, mock_client(), names=['pikachu', 'squirtle'])
    assert restored.changed == 2
    assert restored.events == 3
    with Session(engine) as db:
        assert db.get(Pokemon, 25).stats['speed'] == 55  # Synthetic fixture, not live data.
        assert db.get(Pokemon, 7).stats['attack'] == 50
    assert sync(engine, mock_client(), names=['pikachu', 'squirtle']).events == 0


@pytest.mark.parametrize('invalid', [
    'squirtle:attack=50', 'unknown:speed=80', 'pikachu:strength=80',
    'pikachu:speed=-1', 'pikachu:speed=fast', 'pikachu:speed=80',
])
def test_invalid_or_noop_edit_rejects_the_whole_batch(client, invalid):
    engine = client.app.state.engine
    with pytest.raises(ValueError):
        rewind(engine, ['pikachu:speed=80', invalid])
    with Session(engine) as db:
        assert db.get(Pokemon, 25).stats['speed'] == 55
        assert db.exec(select(ChangeEvent)).all() == []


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


def test_demo_cli_reports_rejection_without_partial_write(client, database_url, monkeypatch, capsys):
    from app.demo import main
    monkeypatch.setenv('DATABASE_URL', database_url)
    assert main(['rewind', 'pikachu:speed=80', 'squirtle:attack=50']) == 1
    assert 'nothing saved' in capsys.readouterr().err
