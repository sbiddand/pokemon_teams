from types import SimpleNamespace

import pytest
from sqlmodel import Session

from app import alerts
from app.models import ChangeEvent
from app.sync import sync
from tests.fakes import ROSTER, mock_client

NOW = 1_800_000_000


@pytest.fixture(autouse=True)
def fixed_alert_clock(monkeypatch):
    monkeypatch.setattr(alerts, "time", SimpleNamespace(time=lambda: NOW))


def login(client, name):
    assert client.post('/api/session', json={'username': name}).status_code == 200


def team(client, name, ids):
    response = client.post('/api/teams', json={'name': name, 'pokemon_ids': ids})
    assert response.status_code == 201
    return response.json()


def change(client, overrides, now=NOW):
    return sync(client.app.state.engine, mock_client(overrides=overrides), now=now)


def test_ten_changes_six_relevant_grouped_once_and_profile_dismissal(client):
    login(client, 'ash')
    team(client, 'Team A', [1, 4, 6, 7])
    team(client, 'Team B', [7, 9, 25])
    login(client, 'brock')
    team(client, 'Brock team', [25])
    login(client, 'misty')
    team(client, 'Misty draft', [])
    assert change(client, {pid: {'stats.speed': 99} for pid in ROSTER}).events == 10
    assert client.get('/api/alerts').json()['teams'] == []
    login(client, 'ash')
    summary = client.get('/api/alerts').json()
    assert summary['pokemon_count'] == 6
    assert [t['name'] for t in summary['teams']] == ['Team A', 'Team B']
    assert [len(t['pokemon']) for t in summary['teams']] == [4, 3]
    assert summary['teams'][0]['pokemon'][-1]['id'] == summary['teams'][1]['pokemon'][0]['id'] == 7
    assert summary['detected_at'] == '2027-01-15T08:00:00Z'
    assert client.put('/api/alerts/dismiss', json={'through': summary['latest_event_id']}).status_code == 204
    assert client.get('/api/alerts').json()['teams'] == []
    login(client, 'brock')
    assert client.get('/api/alerts').json()['pokemon_count'] == 1
    login(client, 'ash')
    assert client.get('/api/alerts').json()['teams'] == []  # New session, persistent watermark.


def test_window_includes_exact_boundary_excludes_old_and_future(trainer):
    team(trainer, 'Starters', [25])
    with Session(trainer.app.state.engine) as db:
        for field, when in [('stats.hp', NOW - 8 * 86400),
                            ('stats.speed', NOW - 7 * 86400),
                            ('name', NOW + 1)]:
            db.add(ChangeEvent(pokemon_id=25, field=field, old_value=80, new_value=90, detected_at=when))
        db.commit()
    summary = trainer.get('/api/alerts').json()
    assert summary['pokemon_count'] == 1
    assert summary['teams'][0]['pokemon'][0]['changes'] == [
        {'field': 'stats.speed', 'old': 80, 'new': 90, 'detected_at': '2027-01-08T08:00:00Z'}]
    assert summary['latest_event_id'] == 2


def test_stale_dismissal_keeps_new_events_and_never_rewinds_marker(trainer):
    team(trainer, 'Electric', [25])
    change(trainer, {25: {'stats.speed': 80}})
    displayed = trainer.get('/api/alerts').json()['latest_event_id']
    change(trainer, {25: {'stats.speed': 90}})
    for _ in range(2):
        assert trainer.put('/api/alerts/dismiss', json={'through': displayed}).status_code == 204
    newer = trainer.get('/api/alerts').json()
    assert newer['latest_event_id'] > displayed
    assert newer['teams'][0]['pokemon'][0]['changes'] == [
        {'field': 'stats.speed', 'old': 80, 'new': 90, 'detected_at': '2027-01-15T08:00:00Z'}]
    trainer.put('/api/alerts/dismiss', json={'through': newer['latest_event_id']})
    trainer.put('/api/alerts/dismiss', json={'through': displayed})
    assert trainer.get('/api/alerts').json()['teams'] == []


def test_current_membership_and_watermark_cover_later_additions(trainer):
    saved = team(trainer, 'Starter', [7])
    change(trainer, {25: {'stats.speed': 80}})
    assert trainer.get('/api/alerts').json()['teams'] == []
    trainer.put(f"/api/teams/{saved['id']}", json={'name': 'Starter', 'pokemon_ids': [25]})
    assert trainer.get('/api/alerts').json()['pokemon_count'] == 1
    change(trainer, {25: {'stats.speed': 90}, 7: {'stats.speed': 70}})
    visible = trainer.get('/api/alerts').json()['latest_event_id']
    trainer.put('/api/alerts/dismiss', json={'through': visible})
    # Squirtle's earlier event is below the global watermark, although not relevant at dismissal.
    trainer.put(f"/api/teams/{saved['id']}", json={'name': 'Starter', 'pokemon_ids': [7]})
    assert trainer.get('/api/alerts').json()['teams'] == []


def test_record_only_fields_do_not_alert_and_unaffected_team_gets_nothing(trainer):
    team(trainer, 'Electric', [25])
    assert change(trainer, {25: {'sprite': 'https://example.test/new.png', 'species_id': 99}}).events == 2
    assert trainer.get('/api/alerts').json()['teams'] == []
    login(trainer, 'misty')
    team(trainer, 'Water', [7])
    change(trainer, {25: {'stats.speed': 90}})
    assert trainer.get('/api/alerts').json()['teams'] == []


def test_name_and_types_alert_with_old_and_new_values(trainer):
    team(trainer, 'Electric', [25])
    change(trainer, {25: {'name': 'new-name', 'types': ['electric', 'flying']}})
    pokemon = trainer.get('/api/alerts').json()['teams'][0]['pokemon'][0]
    assert pokemon['name'] == 'new-name'
    assert pokemon['changes'] == [
        {'field': 'name', 'old': 'pikachu', 'new': 'new-name', 'detected_at': '2027-01-15T08:00:00Z'},
        {'field': 'types', 'old': ['electric'], 'new': ['electric', 'flying'], 'detected_at': '2027-01-15T08:00:00Z'},
    ]


def test_identical_changes_keep_their_individual_detection_times(trainer):
    team(trainer, 'Water', [7])
    with Session(trainer.app.state.engine) as db:
        for when in [NOW - 3600, NOW]:
            db.add(ChangeEvent(pokemon_id=7, field='stats.attack', old_value=40,
                               new_value=48, detected_at=when))
        db.commit()
    summary = trainer.get('/api/alerts').json()
    assert summary['pokemon_count'] == 1
    assert summary['detected_at'] == '2027-01-15T08:00:00Z'
    assert summary['teams'][0]['pokemon'][0]['changes'] == [
        {'field': 'stats.attack', 'old': 40, 'new': 48, 'detected_at': '2027-01-15T07:00:00Z'},
        {'field': 'stats.attack', 'old': 40, 'new': 48, 'detected_at': '2027-01-15T08:00:00Z'},
    ]
    assert trainer.put('/api/alerts/dismiss', json={'through': summary['latest_event_id']}).status_code == 204
    assert trainer.get('/api/alerts').json()['teams'] == []


def test_alert_endpoints_require_session_and_reject_future_watermarks(client):
    assert client.get('/api/alerts').status_code == 401
    assert client.put('/api/alerts/dismiss', json={'through': 0}).status_code == 401
    login(client, 'ash')
    for value in [-1, 9999, '1', True]:
        assert client.put('/api/alerts/dismiss', json={'through': value}).status_code == 422
    assert client.put('/api/alerts/dismiss', json={'through': 0}).status_code == 204
