from pathlib import Path

from counter.storage import StatsStorage


def test_empty_storage_returns_zeros(tmp_path: Path) -> None:
    storage = StatsStorage(tmp_path / "stats.db")

    result = storage.get_counts("2026-11-26", "2026-11-", "2026-")

    assert result == {
        "visits": {"day": 0, "month": 0, "year": 0, "all": 0},
        "unique_visits": {"day": 0, "month": 0, "year": 0, "all": 0},
    }


def test_add_hit_counts_and_deduplicates_unique(tmp_path: Path) -> None:
    storage = StatsStorage(tmp_path / "stats.db")

    storage.add_hit("2025-12-31", "alice")
    storage.add_hit("2026-10-05", "bob")
    storage.add_hit("2026-11-25", "alice")
    storage.add_hit("2026-11-25", "alice")
    storage.add_hit("2026-11-26", "alice")
    storage.add_hit("2026-11-26", "carol")

    result = storage.get_counts("2026-11-26", "2026-11-", "2026-")

    assert result["visits"] == {"day": 2, "month": 4, "year": 5, "all": 6}
    assert result["unique_visits"] == {"day": 2, "month": 2, "year": 3, "all": 3}


def test_storage_persists_between_instances(tmp_path: Path) -> None:
    db_file = tmp_path / "persisted.db"
    storage_before = StatsStorage(db_file)
    storage_before.add_hit("2026-11-26", "u1")
    storage_before.add_hit("2026-11-26", "u1")
    storage_before.add_hit("2026-11-25", "u2")

    storage_after = StatsStorage(db_file)
    result = storage_after.get_counts("2026-11-26", "2026-11-", "2026-")

    assert result["visits"]["day"] == 2
    assert result["visits"]["month"] == 3
    assert result["unique_visits"]["day"] == 1
    assert result["unique_visits"]["month"] == 2