from service import make_app


def test_index_reports_version():
    client = make_app(version="1.0.0").test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert response.json == {"service": "release-lab", "version": "1.0.0"}


def test_health_returns_200():
    response = make_app(version="1.0.0").test_client().get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_release_metadata_can_become_visible():
    client = make_app(version="1.0.1", channel="release").test_client()
    payload = client.get("/").json
    assert payload["channel"] == "release"
    assert payload["health_path"] == "/health"


def test_invalid_route_remains_404():
    response = make_app(version="1.0.0").test_client().get("/other")
    assert response.status_code == 404
