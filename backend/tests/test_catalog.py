def test_pagination_and_normalized_fields(client):
    first = client.get("/api/pokemon?limit=2").json()
    assert first["total"] == 10
    assert [p["id"] for p in first["items"]] == [1, 4]
    assert set(first["items"][0]) == {"id", "name", "species_id", "types", "stats", "sprite"}
    last = client.get("/api/pokemon?offset=9&limit=2").json()
    assert [p["name"] for p in last["items"]] == ["charizard-mega-x"]


def test_search_by_name_or_number(client):
    assert [p["id"] for p in client.get("/api/pokemon?q=MEWTWO").json()["items"]] == [150]
    assert [p["id"] for p in client.get("/api/pokemon?q=150").json()["items"]] == [150]
    assert [p["id"] for p in client.get("/api/pokemon?q=chariz").json()["items"]] == [6, 10034]
    assert client.get("/api/pokemon?q=not-a-pokemon").json()["total"] == 0
    assert client.get("/api/pokemon?q=%25").json()["total"] == 0  # LIKE wildcards are escaped.


def test_pagination_validation(client):
    assert client.get("/api/pokemon?limit=100").status_code == 422
    assert client.get("/api/pokemon?offset=-1").status_code == 422


def test_health_reports_synced_catalogue(client):
    assert client.get("/api/health").json() == {"status": "ok", "pokemon": 10}
