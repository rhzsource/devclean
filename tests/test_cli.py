import os
import stat
from datetime import timedelta
from pathlib import Path

import pytest
from conftest import NOW, Touch

from devclean.cli import EXIT_OK, EXIT_USAGE, main

Capture = pytest.CaptureFixture[str]


@pytest.fixture
def projects(tmp_path: Path, touch: Touch) -> Path:
    touch("web/package.json", modified=NOW - timedelta(days=100))
    touch("web/node_modules/big.js", size=4096)
    touch("api/pyproject.toml")
    touch("api/.venv/pyvenv.cfg", size=512)
    touch("notes/build/keep.txt")
    return tmp_path


def run(*args: str) -> int:
    return main(list(args), now=NOW)


def test_scan_lists_and_sums(projects: Path, capsys: Capture) -> None:
    assert run("scan", str(projects)) == EXIT_OK

    out = capsys.readouterr().out
    lines = out.splitlines()
    assert lines[0].split() == ["SIZE", "IDLE", "KIND", "PATH"]
    assert "web/node_modules" in lines[1]
    assert "api/.venv" in lines[2]
    assert "2 items, 4.5 KB reclaimable." in out
    assert "notes/build" not in out
    assert (projects / "web/node_modules").exists()


def test_older_than_filters_recent_projects(projects: Path, capsys: Capture) -> None:
    run("scan", str(projects), "--older-than", "30d")

    out = capsys.readouterr().out
    assert "web/node_modules" in out
    assert "api/.venv" not in out


def test_only_filters_ecosystems(projects: Path, capsys: Capture) -> None:
    run("scan", str(projects), "--only", "python")

    out = capsys.readouterr().out
    assert "api/.venv" in out
    assert "node_modules" not in out


def test_clean_dry_run_keeps_everything(projects: Path, capsys: Capture) -> None:
    assert run("clean", str(projects), "--dry-run") == EXIT_OK

    assert "Would remove 2 items and free 4.5 KB." in capsys.readouterr().out
    assert (projects / "web/node_modules").exists()
    assert (projects / "api/.venv").exists()


def test_clean_asks_and_aborts_by_default(projects: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("builtins.input", lambda _: "")

    assert run("clean", str(projects)) == EXIT_OK

    assert "Aborted." in capsys.readouterr().out
    assert (projects / "web/node_modules").exists()


def test_clean_removes_after_confirmation(projects: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("builtins.input", lambda _: "y")

    assert run("clean", str(projects)) == EXIT_OK

    assert "Freed 4.5 KB." in capsys.readouterr().out
    assert not (projects / "web/node_modules").exists()
    assert not (projects / "api/.venv").exists()
    assert (projects / "web/package.json").exists()
    assert (projects / "notes/build/keep.txt").exists()


def test_clean_yes_handles_read_only_files(projects: Path, touch: Touch) -> None:
    locked = touch("web/node_modules/locked.js")
    os.chmod(locked, stat.S_IREAD)

    assert run("clean", str(projects), "--yes", "--only", "node") == EXIT_OK
    assert not (projects / "web/node_modules").exists()


def test_nothing_to_clean(tmp_path: Path, capsys: Capture) -> None:
    assert run("scan", str(tmp_path)) == EXIT_OK
    assert "Nothing to clean." in capsys.readouterr().out


def test_missing_directory(tmp_path: Path, capsys: Capture) -> None:
    assert run("scan", str(tmp_path / "missing")) == EXIT_USAGE
    assert "not a directory" in capsys.readouterr().err


@pytest.mark.parametrize("args", [["--older-than", "soon"], ["--only", "cobol"], ["--sort", "color"]])
def test_invalid_arguments(tmp_path: Path, args: list[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        run("scan", str(tmp_path), *args)
    assert exc.value.code == EXIT_USAGE
