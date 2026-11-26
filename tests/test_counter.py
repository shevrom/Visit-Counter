"""Модульные тесты для counter/counter.py."""

from datetime import date
from pathlib import Path

import pytest

from counter.counter import CounterError, VisitCounter
from counter.storage import StatsStorage


@pytest.fixture
def visit_counter(tmp_path: Path) -> VisitCounter:
    return VisitCounter(StatsStorage(tmp_path / "counter.db"))


def test_hit_and_stats_by_periods(visit_counter: VisitCounter) -> None:
    res = visit_counter.hit("  alice  ", date(2026, 11, 26))
    assert res == {"status": "ok", "day": "2026-11-26", "visitor_id": "alice"}

    visit_counter.hit("alice", "2026-11-26")
    visit_counter.hit("bob", "2026-11-01")
    visit_counter.hit("carol", "2026-01-15")
    visit_counter.hit("alice", "2025-05-10")

    stats = visit_counter.stats("2026-11-26")

    assert stats["date"] == "2026-11-26"
    assert stats["visits"] == {"day": 2, "month": 3, "year": 4, "all": 5}
    assert stats["unique_visits"] == {"day": 1, "month": 2, "year": 3, "all": 3}


def test_hit_uses_today_by_default(visit_counter: VisitCounter) -> None:
    res = visit_counter.hit("u1")
    today_stats = visit_counter.stats()

    assert res["day"] == today_stats["date"]
    assert today_stats["visits"]["day"] == 1


@pytest.mark.parametrize("bad_id", ["", "   ", "x" * 257, 123])
def test_hit_rejects_invalid_visitor_id(
    visit_counter: VisitCounter, bad_id: object
) -> None:
    with pytest.raises(CounterError):
        visit_counter.hit(bad_id)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_date", ["2026-99-99", "not-a-date", 12345])
def test_rejects_invalid_date(
    visit_counter: VisitCounter, bad_date: object
) -> None:
    with pytest.raises(CounterError):
        visit_counter.stats(statistics_date=bad_date)  # type: ignore[arg-type]


def test_load_batch_processes_valid_and_collects_errors(
    visit_counter: VisitCounter,
) -> None:
    lines = [
        "# комментарий",
        "   ",
        "alice,2020-01-15",
        "bob",
        "carol,bad-date",
        "   ,2020-01-15",
    ]

    ok, errors = visit_counter.load_batch(lines)

    assert ok == 2
    assert len(errors) == 2
    assert "Строка 5:" in errors[0]
    assert "Строка 6:" in errors[1]
    assert visit_counter.stats("2020-01-15")["visits"]["day"] == 1
    assert visit_counter.stats("2020-01-15")["visits"]["all"] == 2