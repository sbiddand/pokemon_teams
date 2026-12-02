import httpx
from sqlmodel import Session
from app.models import ResourceCache


def test_complete_index_pagination_and_normalized_fields(client):
    first = client.get('/api/pokemon?limit=2').json()
    assert first['total'] == 10
    assert [p['id'] for p in first['items']] == [1, 4]
    assert len(first['items'][0]['stats']) == 6
    assert first['items'][0]['species_id'] == 1
    last = client.get('/api/pokemon?offset=9&limit=2').json()
    assert last['items'][0]['name'] == 'charizard-mega-x'
    assert last['items'][0]['species_id'] == 6


def test_search_is_global_and_cached(client):
    found = client.get('/api/pokemon?q=MEWTWO').json()
    assert [p['id'] for p in found['items']] == [150]
    count = len(client.app.state.upstream_requests)
    assert client.get('/api/pokemon?q=150').json()['items'] == found['items']
    assert len(client.app.state.upstream_requests) == count
    assert client.get('/api/pokemon?q=not-a-pokemon').json()['total'] == 0


def test_upstream_failure_preserves_cache(client):
    cached = client.get('/api/pokemon?limit=2').json()
    client.app.state.catalog.close()
    client.app.state.catalog.client = httpx.Client(base_url='https://pokeapi.co/api/v2/',
        transport=httpx.MockTransport(lambda request: httpx.Response(503)))
    assert client.get('/api/pokemon?limit=2').json() == cached
    assert client.get('/api/pokemon?offset=2&limit=2').status_code == 502
    with Session(client.app.state.engine) as db:
        assert db.get(ResourceCache, 'pokemon/6') is None
        assert db.get(ResourceCache, 'pokemon/1') is not None


def test_pagination_validation(client):
    assert client.get('/api/pokemon?limit=100').status_code == 422
    assert client.get('/api/pokemon?offset=-1').status_code == 422
