import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlmodel import Session, select

from app.rewind import rewind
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


def test_rewind_module_updates_configured_database_without_events(client, database_url):
    result = subprocess.run(
        [sys.executable, '-m', 'app.rewind', 'pikachu:speed=80', 'squirtle:attack=40'],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'DATABASE_URL': database_url},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert 'Stored pikachu speed: 55 → 80' in result.stdout
    assert 'Stored squirtle attack: 50 → 40' in result.stdout
    assert 'Rewound 2 stat(s). No events recorded.' in result.stdout
    with Session(client.app.state.engine) as db:
        assert db.get(Pokemon, 25).stats['speed'] == 80
        assert db.get(Pokemon, 7).stats['attack'] == 40
        assert db.exec(select(ChangeEvent)).all() == []


def test_rewind_cli_reports_rejection_without_partial_write(client, database_url, monkeypatch, capsys):
    from app.rewind import main
    monkeypatch.setenv('DATABASE_URL', database_url)
    assert main(['pikachu:speed=80', 'squirtle:attack=50']) == 1
    assert 'nothing saved' in capsys.readouterr().err
