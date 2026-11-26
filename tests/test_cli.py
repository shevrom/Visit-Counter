"""Модульные тесты для counter/cli.py."""

import json
import sys
from pathlib import Path

import pytest
import uvicorn

from counter.cli import main


def test_cli_no_command_prints_help(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["main.py"])

    code = main()
    captured = capsys.readouterr()

    assert code == 0
    assert "usage:" in captured.out


def test_cli_hit_and_stats(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db_path = tmp_path / "cli.db"

    monkeypatch.setattr(
        sys, "argv", ["main.py", "--db", str(db_path), "hit", "alice", "--date", "2026-11-26"]
    )
    assert main() == 0
    hit_out = json.loads(capsys.readouterr().out)
    assert hit_out["visitor_id"] == "alice"

    monkeypatch.setattr(
        sys, "argv", ["main.py", "--db", str(db_path), "stats", "--date", "2026-11-26"]
    )
    assert main() == 0
    stats_out = json.loads(capsys.readouterr().out)
    assert stats_out["visits"]["day"] == 1
    assert stats_out["unique_visits"]["day"] == 1


def test_cli_batch_success_and_partial_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db_path = tmp_path / "batch.db"

    ok_file = tmp_path / "ok.txt"
    ok_file.write_text("u1,2026-11-26\nu2,2026-11-26\n", encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["main.py", "--db", str(db_path), "batch", str(ok_file)]
    )
    assert main() == 0
    assert "Обработано: 2, ошибок: 0" in capsys.readouterr().out

    bad_file = tmp_path / "bad.txt"
    bad_file.write_text("u3,bad-date\n", encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["main.py", "--db", str(db_path), "batch", str(bad_file)]
    )
    assert main() == 1
    captured = capsys.readouterr()
    assert "ошибок: 1" in captured.out
    assert "Строка 1:" in captured.err


def test_cli_missing_batch_file_and_debug_traceback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db_path = tmp_path / "err.db"
    missing = tmp_path / "missing.txt"

    # Обычный режим: понятная ошибка, без Traceback
    monkeypatch.setattr(
        sys, "argv", ["main.py", "--db", str(db_path), "batch", str(missing)]
    )
    assert main() == 1
    err_normal = capsys.readouterr().err
    assert "Ошибка:" in err_normal
    assert "Traceback" not in err_normal

    # Режим --debug: Traceback выводится
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "--debug", "--db", str(db_path), "batch", str(missing)],
    )
    assert main() == 1
    err_debug = capsys.readouterr().err
    assert "Traceback" in err_debug


def test_cli_serve_invokes_uvicorn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    called: dict[str, object] = {}

    def fake_run(app, host: str, port: int, workers: int) -> None:
        called["app"] = app
        called["host"] = host
        called["port"] = port
        called["workers"] = workers

    monkeypatch.setattr(uvicorn, "run", fake_run)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "--db",
            str(tmp_path / "srv.db"),
            "serve",
            "--host",
            "0.0.0.0",
            "--port",
            "9090",
        ],
    )

    assert main() == 0
    assert called["host"] == "0.0.0.0"
    assert called["port"] == 9090
    assert called["workers"] == 1