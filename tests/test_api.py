from fastapi.testclient import TestClient

from backend.main import create_app
from backend.store import Store
from shared.llm import strip_code_fences


def make_client() -> TestClient:
    # simulate=False keeps the background loop out of tests.
    app = create_app(store=Store(":memory:"), simulate=False, seed=1)
    return TestClient(app)


def test_health_endpoint():
    with make_client() as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_town_endpoint_describes_clock_and_all_sectors():
    with make_client() as client:
        data = client.get("/town").json()
        assert data["clock"]["label"] == "Day 1, 06:00"
        names = [s["name"] for s in data["sectors"]]
        assert len(names) == 17
        assert {"power", "malls", "roads", "city_manager"} <= set(names)
        assert {"title", "headline", "metrics", "decision"} <= data["sectors"][0].keys()
        assert data["log"] == []


def test_dashboard_is_served_at_root():
    with make_client() as client:
        response = client.get("/")
        assert response.status_code == 200
        assert "Smart Town" in response.text


def test_strip_code_fences_handles_plain_text():
    assert strip_code_fences(" hi ") == "hi"
