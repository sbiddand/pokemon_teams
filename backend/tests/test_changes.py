from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import event
from sqlmodel import Session, SQLModel, select

from app.db import make_engine
from app.models import ChangeEvent, Pokemon
from app.sync import sync
from tests.fakes import mock_client


def events(engine):
    with Session(engine) as db:
        return db.exec(select(ChangeEvent).order_by(ChangeEvent.id)).all()


@pytest.fixture
def empty_engine(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'empty.db'}")
    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


def test_baseline_one_field_and_repeat(empty_engine):
    first = sync(empty_engine, mock_client(), now=1000)
    assert first.fetched == 10
    assert first.changed == first.events == 0
    assert events(empty_engine) == []
    overrides = {25: {"stats.speed": 90}}
    changed = sync(empty_engine, mock_client(overrides=overrides), now=2000)
    assert (changed.fetched, changed.changed, changed.events, changed.failed) == (10, 1, 1, [])
    recorded = events(empty_engine)
    assert len(recorded) == 1
    assert (recorded[0].pokemon_id, recorded[0].field, recorded[0].old_value,
            recorded[0].new_value, recorded[0].detected_at) == (25, "stats.speed", 55, 90, 2000)
    assert sync(empty_engine, mock_client(overrides=overrides), now=3000).events == 0
    assert len(events(empty_engine)) == 1


@pytest.mark.parametrize("field,value", [
    ("sprite", "https://example.test/new.png"), ("species_id", 100),
    ("types", ["electric", "flying"]), ("name", "renamed-pikachu"),
])
def test_every_consumed_field_is_recorded(client, field, value):
    engine = client.app.state.engine
    result = sync(engine, mock_client(overrides={25: {field: value}}))
    assert result.events == 1
    assert events(engine)[0].field == field
    assert events(engine)[0].new_value == value


def test_failed_detail_preserves_baseline_and_records_nothing(client):
    engine = client.app.state.engine
    result = sync(engine, mock_client(overrides={25: {"stats.speed": 90}}, failing={25}))
    assert (result.fetched, result.changed, result.events, result.failed) == (9, 0, 0, [25])
    assert events(engine) == []
    with Session(engine) as db:
        assert db.get(Pokemon, 25).stats["speed"] == 55


def test_targeted_skips_index_and_matches_full_diff(client, empty_engine):
    engine = client.app.state.engine
    sync(empty_engine, mock_client())
    overrides = {25: {"stats.speed": 90}, 7: {"stats.attack": 40}}
    full = sync(engine, mock_client(overrides=overrides), now=2000)
    requests = []
    targeted = sync(empty_engine, mock_client(requests, overrides=overrides),
                    names=["pikachu", "squirtle"], now=2000)
    assert targeted.fetched == 2
    assert all("pokemon?" not in url for url in requests)
    assert {c["pokemon"] for c in full.changes} == {"pikachu", "squirtle"}
    signature = lambda records: sorted((e.pokemon_id, e.field, e.old_value, e.new_value, e.detected_at) for e in records)
    assert signature(events(engine)) == signature(events(empty_engine))
    assert sync(empty_engine, mock_client(overrides=overrides), names=["pikachu", "squirtle"]).events == 0


def test_overlapping_runs_compare_after_acquiring_write_lock(client, monkeypatch):
    import app.sync as module
    barrier = Barrier(2)
    original = module.get_json

    def synchronized_fetch(upstream, url):
        payload = original(upstream, url)
        barrier.wait(timeout=10)  # Both have fetched the same change before either writes.
        return payload

    monkeypatch.setattr(module, "get_json", synchronized_fetch)
    engine = client.app.state.engine

    def run():
        with mock_client(overrides={25: {"stats.speed": 90}}) as upstream:
            return sync(engine, upstream, names=["pikachu"])

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: run(), range(2)))
    assert sorted(result.events for result in results) == [0, 1]
    assert len(events(engine)) == 1


def test_failed_save_rolls_back_event_and_pokemon_together(client):
    engine = client.app.state.engine

    def fail_update(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("UPDATE pokemon"):
            raise RuntimeError("simulated failed write")

    event.listen(engine, "before_cursor_execute", fail_update)
    try:
        with pytest.raises(RuntimeError, match="simulated failed write"):
            sync(engine, mock_client(overrides={25: {"stats.speed": 90}}))
    finally:
        event.remove(engine, "before_cursor_execute", fail_update)
    assert events(engine) == []
    with Session(engine) as db:
        assert db.get(Pokemon, 25).stats["speed"] == 55


def test_targeted_failures_and_duplicate_names(client):
    result = sync(client.app.state.engine, mock_client(), names=["pikachu", "PIKACHU", "unknown"])
    assert result.fetched == 1
    assert result.failed == ["unknown"]
    assert result.events == 0
