import sqlite3
from pathlib import Path


class StatsStorage:
    """Хранилище счётчиков и уникальных посетителей в день на базе SQLite"""

    def __init__(self, db_path: str | Path = "stats.db") -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, timeout=10.0)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_totals (
                    day TEXT PRIMARY KEY,
                    count INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_visitors (
                    day TEXT NOT NULL,
                    visitor_id TEXT NOT NULL,
                    PRIMARY KEY (day, visitor_id)
                )
                """
            )

    def add_hit(self, day: str, visitor_id: str) -> None:
        """Записать посещение за указанный день (YYYY-MM-DD)."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO daily_totals (day, count) VALUES (?, 1)
                ON CONFLICT(day) DO UPDATE SET count = count + 1
                """,
                (day,),
            )
            conn.execute(
                "INSERT OR IGNORE INTO daily_visitors (day, visitor_id) VALUES (?, ?)",
                (day, visitor_id),
            )

    def get_counts(self, day: str, month_prefix: str, year_prefix: str) -> dict:
        """Вернуть общие и уникальные посещения за день, месяц, год и всё время."""
        with self._connect() as conn:
            visits = {
                "day": conn.execute(
                    "SELECT COALESCE(SUM(count), 0) FROM daily_totals WHERE day = ?",
                    (day,),
                ).fetchone()[0],
                "month": conn.execute(
                    "SELECT COALESCE(SUM(count), 0) FROM daily_totals WHERE day LIKE ?",
                    (f"{month_prefix}%",),
                ).fetchone()[0],
                "year": conn.execute(
                    "SELECT COALESCE(SUM(count), 0) FROM daily_totals WHERE day LIKE ?",
                    (f"{year_prefix}%",),
                ).fetchone()[0],
                "all": conn.execute(
                    "SELECT COALESCE(SUM(count), 0) FROM daily_totals"
                ).fetchone()[0],
            }
            unique = {
                "day": conn.execute(
                    "SELECT COUNT(*) FROM daily_visitors WHERE day = ?",
                    (day,),
                ).fetchone()[0],
                "month": conn.execute(
                    "SELECT COUNT(DISTINCT visitor_id) FROM daily_visitors WHERE day LIKE ?",
                    (f"{month_prefix}%",),
                ).fetchone()[0],
                "year": conn.execute(
                    "SELECT COUNT(DISTINCT visitor_id) FROM daily_visitors WHERE day LIKE ?",
                    (f"{year_prefix}%",),
                ).fetchone()[0],
                "all": conn.execute(
                    "SELECT COUNT(DISTINCT visitor_id) FROM daily_visitors"
                ).fetchone()[0],
            }
        return {"visits": visits, "unique_visits": unique}