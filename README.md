# Visit Counter

Простой web-сервер и CLI-утилита для учёта посещений и получения статистики (за день, месяц, год и всё время) с сохранением данных между перезапусками.

**Автор:** Шевенионов Роман

## Возможности

- **Web-сервер (FastAPI):**
  - `GET /hit` и `POST /hit` — регистрация посещения (`visitor_id` из query-параметра или по IP / `X-Forwarded-For`).
  - `GET /stats` — статистика общих и уникальных посещений за день, месяц, год и всё время (опционально `?date=YYYY-MM-DD`).
- **Персистентность:** статистика сохраняется в SQLite (`WAL`-режим) и не теряется при перезапуске.
- **CLI и пакетный режим:**
  - справка по `-h` / `--help`;
  - команды `serve`, `hit`, `stats`, `batch`;
  - обработка ошибок без вывода `Traceback` (полный стек включается флагом `--debug`).

## Структура проекта

```text
Visit-Counter/
├── main.py                  # Точка входа
├── README.md                # Документация проекта
├── counter/
│   ├── __init__.py
│   ├── storage.py           # Слой хранения данных в SQLite
│   ├── counter.py           # Бизнес-логика счётчика (отделена от Web и CLI)
│   ├── server.py            # HTTP-интерфейс на FastAPI
│   └── cli.py               # Парсер аргументов и консольные команды
└── tests/
    ├── test_storage.py      # Тесты для counter/storage.py
    ├── test_counter.py      # Тесты для counter/counter.py
    ├── test_server.py       # Тесты для counter/server.py
    └── test_cli.py          # Тесты для counter/cli.py
```

## Установка зависимостей

```bash
pip install fastapi uvicorn
```

Для запуска тестов и проверки покрытия:

```bash
pip install pytest coverage httpx
```

## Примеры использования

### Справка

```bash
python main.py --help
python main.py serve --help
```

### Запуск web-сервера

```bash
python main.py --db stats.db serve --host 127.0.0.1 --port 8000
```

Примеры HTTP-запросов:

```bash
curl -X POST "http://127.0.0.1:8000/hit?visitor_id=alice"
curl "http://127.0.0.1:8000/stats"
curl "http://127.0.0.1:8000/stats?date=2026-11-26"
```

### Работа через CLI и пакетный режим

```bash
python main.py hit alice --date 2026-11-26
python main.py stats --date 2026-11-26
python main.py batch visits.txt
```

Формат строк в `visits.txt` (пустые строки и `#` пропускаются):

```text
# список посещений
alice,2026-11-26
bob
```

### Режим отладки

```bash
python main.py --debug stats --date bad-date
```

## Тестирование и покрытие

```bash
python -m pytest -v
coverage run --source=counter -m pytest
coverage report -m
```