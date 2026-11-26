"""Модульные тесты для counter/server.py."""

from pathlib import Path

from fastapi.testclient import TestClient

from counter.counter import VisitCounter
from counter.server import create_app
from counter.storage import StatsStorage


def _make_client(tmp_path: Path, debug: bool = False) -> TestClient:
    counter = VisitCounter(StatsStorage(tmp_path / "server.db"))
    app = create_app(counter, debug=debug)
    return TestClient(app, raise_server_exceptions=False)


def test_hit_get_post_and_stats(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    r1 = client.get("/hit", params={"visitor_id": "alice"})
    r2 = client.post("/hit", params={"visitor_id": "bob"})
    # Без visitor_id берёт IP или X-Forwarded-For
    r3 = client.post("/hit", headers={"X-Forwarded-For": "10.0.0.1, 10.0.0.2"})
    r4 = client.get("/hit")

    assert r1.status_code == 200
    assert r1.json()["visitor_id"] == "alice"
    assert r2.status_code == 200
    assert r3.json()["visitor_id"] == "10.0.0.1"
    assert r4.status_code == 200

    stats_resp = client.get("/stats")
    assert stats_resp.status_code == 200
    data = stats_resp.json()
    assert data["visits"]["day"] == 4
    assert data["unique_visits"]["day"] == 4


def test_server_validation_error_returns_400(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    bad_hit = client.get("/hit", params={"visitor_id": "   "})
    bad_stats = client.get("/stats", params={"date": "invalid-date"})

    assert bad_hit.status_code == 400
    assert "error" in bad_hit.json()
    assert bad_stats.status_code == 400
    assert "error" in bad_stats.json()


def test_server_unexpected_error_returns_500_without_crash(
    tmp_path: Path, capsys
) -> None:
    class BrokenCounter(VisitCounter):
        def stats(self, as_of=None):  # type: ignore[override]
            raise RuntimeError("boom")

    broken = BrokenCounter(StatsStorage(tmp_path / "broken.db"))

    client = TestClient(create_app(broken, debug=False), raise_server_exceptions=False)
    resp = client.get("/stats")
    captured = capsys.readouterr()
    assert resp.status_code == 500
    assert resp.json() == {"error": "Внутренняя ошибка сервера"}
    assert "Traceback" not in captured.err

    debug_client = TestClient(
        create_app(broken, debug=True), raise_server_exceptions=False
    )
    debug_resp = debug_client.get("/stats")
    debug_captured = capsys.readouterr()
    assert debug_resp.status_code == 500
    assert "Traceback" in debug_captured.err