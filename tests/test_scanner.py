from datetime import datetime, timedelta
from pathlib import Path

from conftest import NOW, Touch, found

from devclean.rules import Ecosystem
from devclean.scanner import directory_size, scan

OLD = NOW - timedelta(days=200)


def test_finds_artifacts_across_projects(tmp_path: Path, touch: Touch) -> None:
    touch("web/package.json")
    touch("web/node_modules/react/index.js")
    touch("api/pyproject.toml")
    touch("api/.venv/pyvenv.cfg")
    touch("api/app/__pycache__/main.cpython-313.pyc")
    touch("api/app/main.py")
    touch("game/Cargo.toml")
    touch("game/target/debug/game")
    touch("photos/build/holiday.jpg")

    assert found(tmp_path, scan(tmp_path, now=NOW)) == {
        "web/node_modules": "node",
        "api/.venv": "python",
        "api/app/__pycache__": "python",
        "game/target": "rust",
    }


def test_does_not_descend_into_artifacts_or_vcs(tmp_path: Path, touch: Touch) -> None:
    touch("package.json")
    touch("node_modules/pkg/package.json")
    touch("node_modules/pkg/node_modules/dep/index.js")
    touch(".git/objects/package.json")
    touch(".git/objects/node_modules/x.js")

    assert found(tmp_path, scan(tmp_path, now=NOW)) == {"node_modules": "node"}


def test_reports_total_size(tmp_path: Path, touch: Touch) -> None:
    touch("package.json")
    touch("node_modules/a.js", size=1000)
    touch("node_modules/deep/b.js", size=24)

    [artifact] = scan(tmp_path, now=NOW)
    assert artifact.size == 1024
    assert directory_size(tmp_path / "node_modules") == 1024


def test_ecosystem_filter(tmp_path: Path, touch: Touch) -> None:
    touch("web/package.json")
    touch("web/node_modules/a.js")
    touch("tool/Cargo.toml")
    touch("tool/target/a")

    result = scan(tmp_path, ecosystems=frozenset({Ecosystem.RUST}), now=NOW)
    assert found(tmp_path, result) == {"tool/target": "rust"}


def test_idle_filter_uses_project_files_not_artifact_contents(tmp_path: Path, touch: Touch) -> None:
    touch("old/package.json", modified=OLD)
    touch("old/src/index.js", modified=OLD)
    touch("old/node_modules/fresh.js", modified=NOW)
    touch("active/package.json", modified=OLD)
    touch("active/src/index.js", modified=NOW - timedelta(days=2))
    touch("active/node_modules/a.js", modified=OLD)

    result = scan(tmp_path, idle_for=timedelta(days=30), now=NOW)

    assert found(tmp_path, result) == {"old/node_modules": "node"}
    [artifact] = result
    assert artifact.last_activity == datetime.fromtimestamp(OLD.timestamp())
    assert artifact.idle(NOW) == timedelta(days=200)


def test_empty_tree(tmp_path: Path) -> None:
    assert scan(tmp_path, now=NOW) == []
