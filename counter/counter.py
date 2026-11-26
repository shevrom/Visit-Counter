from datetime import date, datetime, timezone
from typing import Iterable

from .storage import StatsStorage


class CounterError(Exception):
    """Ошибка валидации или обработки данных счётчика."""


class VisitCounter:
    """Сервис регистрации посещений и получения статистики."""

    def __init__(self, storage: StatsStorage) -> None:
        self.storage = storage

    @staticmethod
    def _parse_date(raw_date: date | str | None) -> date:
        if raw_date is None:
            return datetime.now(timezone.utc).date()
        if isinstance(raw_date, date):
            return raw_date
        try:
            return date.fromisoformat(raw_date.strip())
        except (AttributeError, ValueError) as exc:
            raise CounterError(f"Некорректная дата '{raw_date}', нужен формат YYYY-MM-DD") from exc

    @staticmethod
    def _clean_visitor_id(visitor_id: str) -> str:
        if not isinstance(visitor_id, str) or not visitor_id.strip():
            raise CounterError("visitor_id не должен быть пустым")
        cleaned = visitor_id.strip()
        if len(cleaned) > 256:
            raise CounterError("visitor_id слишком длинный (максимум 256 символов)")
        return cleaned

    def hit(self, visitor_id: str, visited_on: date | str | None = None) -> dict:
        """Зафиксировать посещение и вернуть его параметры."""
        uid = self._clean_visitor_id(visitor_id)
        day = self._parse_date(visited_on).isoformat()
        self.storage.add_hit(day, uid)
        return {"status": "ok", "day": day, "visitor_id": uid}

    def stats(self, statistics_date: date | str | None = None) -> dict:
        """Получить статистику за день, месяц, год и всё время."""
        target = self._parse_date(statistics_date)
        day = target.isoformat()
        month_prefix = f"{target.year:04d}-{target.month:02d}-"
        year_prefix = f"{target.year:04d}-"
        data = self.storage.get_counts(day, month_prefix, year_prefix)
        return {"date": day, **data}

    def load_batch(self, lines: Iterable[str]) -> tuple[int, list[str]]:
        """Обработать строки вида 'visitor_id' или 'visitor_id,YYYY-MM-DD'."""
        ok = 0
        errors: list[str] = []
        for num, line in enumerate(lines, start=1):
            text = line.strip()
            if not text or text.startswith("#"):
                continue
            try:
                if "," in text:
                    uid, raw_date = text.split(",", maxsplit=1)
                    self.hit(uid, raw_date)
                else:
                    self.hit(text)
                ok += 1
            except CounterError as exc:
                errors.append(f"Строка {num}: {exc}")
        return ok, errors
