import argparse
import json
import sqlite3
import sys
import traceback
from pathlib import Path

import uvicorn

from .counter import CounterError, VisitCounter
from .server import create_app
from .storage import StatsStorage


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Простой web-сервер счётчика посещений.")
    parser.add_argument("--db", default="stats.db", help="Путь к файлу SQLite (по умолчанию: stats.db)")
    parser.add_argument("--debug", action="store_true", help="Показывать Traceback при ошибках")

    sub = parser.add_subparsers(dest="command")

    p_serve = sub.add_parser("serve", help="Запустить web-сервер")
    p_serve.add_argument("--host", default="127.0.0.1", help="Хост (по умолчанию: 127.0.0.1)")
    p_serve.add_argument("--port", type=int, default=8000, help="Порт (по умолчанию: 8000)")

    p_hit = sub.add_parser("hit", help="Засчитать посещение")
    p_hit.add_argument("visitor_id", help="Идентификатор посетителя")
    p_hit.add_argument("--date", default=None, help="Дата YYYY-MM-DD (по умолчанию: сегодня UTC)")

    p_stats = sub.add_parser("stats", help="Показать статистику")
    p_stats.add_argument("--date", default=None, help="Опорная дата YYYY-MM-DD")

    p_batch = sub.add_parser("batch", help="Пакетная загрузка посещений из файла")
    p_batch.add_argument("file", help="Путь к файлу со строками 'visitor_id[,YYYY-MM-DD]'")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    try:
        counter = VisitCounter(StatsStorage(args.db))

        if args.command == "serve":
            app = create_app(counter, debug=args.debug)
            uvicorn.run(app, host=args.host, port=args.port, workers=1)
        elif args.command == "hit":
            print(json.dumps(counter.hit(args.visitor_id, args.date), ensure_ascii=False))
        elif args.command == "stats":
            print(json.dumps(counter.stats(args.date), ensure_ascii=False, indent=2))
        elif args.command == "batch":
            path = Path(args.file)
            if not path.is_file():
                raise CounterError(f"Файл не найден: {args.file}")
            with path.open("r", encoding="utf-8") as f:
                ok, errors = counter.load_batch(f)
            print(f"Обработано: {ok}, ошибок: {len(errors)}")
            for err in errors:
                print(err, file=sys.stderr)
            return 1 if errors else 0
        return 0

    except (CounterError, sqlite3.Error, OSError) as exc:
        if args.debug:
            traceback.print_exc()
        else:
            print(f"Ошибка: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
