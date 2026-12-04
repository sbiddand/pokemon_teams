from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import event
from sqlmodel import Session, select

from app.models import ChangeEvent, TypeChart
from app.sync import sync
from app.type_chart import TYPES, parse_type
from tests.fakes import mock_client


def chart(engine):
    with Session(engine) as db:
        return {row.name: row.damage_to for row in db.exec(select(TypeChart)).all()}


def test_chart_baseline_and_targeted_sync_skip(client):
    engine = client.app.state.engine
    assert set(chart(engine)) == set(TYPES)
    assert chart(engine)['electric']['ground'] == 0
    requests = []
    result = sync(engine, mock_client(requests), names=['pikachu'])
    assert result.types_fetched == result.types_changed == result.events == 0
    assert len(requests) == 1


def test_type_change_reaches_attacking_and_defending_teams(trainer):
    trainer.post('/api/teams', json={'name': 'Fire', 'pokemon_ids': [4]})
    engine = trainer.app.state.engine
    upstream = lambda: mock_client(type_overrides={'fire': {'water': 2}})
    result = sync(engine, upstream(), types_only=True)
    assert (result.fetched, result.types_fetched, result.types_changed, result.events) == (0, 18, 1, 5)
    notice = trainer.get('/api/alerts').json()
    assert notice['pokemon_count'] == 1
    assert notice['teams'][0]['pokemon'][0]['changes'] == [
        {'field': 'type_chart.fire.water', 'old': 0.5, 'new': 2, 'detected_at': notice['detected_at']}]
    trainer.put('/api/alerts/dismiss', json={'through': notice['latest_event_id']})
    assert trainer.get('/api/alerts').json()['pokemon_count'] == 0
    trainer.post('/api/session', json={'username': 'brock'})
    trainer.post('/api/teams', json={'name': 'Water', 'pokemon_ids': [7]})
    assert trainer.get('/api/alerts').json()['pokemon_count'] == 1
    trainer.post('/api/session', json={'username': 'misty'})
    trainer.post('/api/teams', json={'name': 'Electric', 'pokemon_ids': [25]})
    assert trainer.get('/api/alerts').json()['pokemon_count'] == 0
    assert sync(engine, upstream(), types_only=True).events == 0


def test_failed_type_fetch_preserves_whole_chart(client):
    engine = client.app.state.engine
    before = chart(engine)
    result = sync(engine, mock_client(failing_types=['fire'], type_overrides={'water': {'fire': 0}}), types_only=True)
    assert result.failed == ['type/fire']
    assert result.types_fetched == 17
    assert result.events == result.types_changed == 0
    assert chart(engine) == before


def test_type_rows_and_events_roll_back_together(client):
    engine = client.app.state.engine
    before = chart(engine)
    def fail(connection, cursor, statement, parameters, context, many):
        if statement.startswith('UPDATE typechart'):
            raise RuntimeError('failed chart write')
    event.listen(engine, 'before_cursor_execute', fail)
    try:
        with pytest.raises(RuntimeError, match='failed chart write'):
            sync(engine, mock_client(type_overrides={'fire': {'water': 2}}), types_only=True)
    finally:
        event.remove(engine, 'before_cursor_execute', fail)
    assert chart(engine) == before
    with Session(engine) as db:
        assert db.exec(select(ChangeEvent)).all() == []


def test_overlapping_chart_syncs_do_not_duplicate_events(client, monkeypatch):
    import app.sync as module
    original, barrier = module.get_json, Barrier(2)
    def fetched(upstream, url):
        result = original(upstream, url)
        if url == 'type/fire/':
            barrier.wait(timeout=10)
        return result
    monkeypatch.setattr(module, 'get_json', fetched)
    def run(_):
        with mock_client(type_overrides={'fire': {'water': 2}}) as upstream:
            return sync(client.app.state.engine, upstream, types_only=True).events
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(run, range(2))) == [0, 5]


def test_type_normalization_rejects_contradictions_and_ignores_order():
    raw = {'name': 'fire', 'damage_relations': {'double_damage_to': [{'name': 'grass'}, {'name': 'ice'}],
            'half_damage_to': [], 'no_damage_to': []}}
    before = parse_type(raw, 'fire').damage_to
    raw['damage_relations']['double_damage_to'].reverse()
    assert parse_type(raw, 'fire').damage_to == before
    raw['damage_relations']['no_damage_to'] = [{'name': 'grass'}]
    with pytest.raises(ValueError):
        parse_type(raw, 'fire')
