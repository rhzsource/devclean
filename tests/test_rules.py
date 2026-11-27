from pathlib import Path

import pytest

from devclean.rules import Ecosystem, match


def make(tmp_path: Path, *files: str) -> None:
    for relative in files:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()


@pytest.mark.parametrize(
    ("files", "candidate", "ecosystem"),
    [
        (["package.json", "node_modules/a/index.js"], "node_modules", Ecosystem.NODE),
        (["package.json", ".next/cache/x"], ".next", Ecosystem.NODE),
        (["Cargo.toml", "target/debug/app"], "target", Ecosystem.RUST),
        (["pom.xml", "target/classes/A.class"], "target", Ecosystem.JVM),
        (["build.gradle.kts", "build/libs/app.jar"], "build", Ecosystem.JVM),
        (["App.csproj", "bin/Debug/app.dll"], "bin", Ecosystem.DOTNET),
        (["App.csproj", "obj/project.assets.json"], "obj", Ecosystem.DOTNET),
        (["pyproject.toml", "dist/pkg.whl"], "dist", Ecosystem.PYTHON),
        (["mod.py", "__pycache__/mod.cpython-313.pyc"], "__pycache__", Ecosystem.PYTHON),
        ([".venv/pyvenv.cfg"], ".venv", Ecosystem.PYTHON),
        (["my-env/pyvenv.cfg"], "my-env", Ecosystem.PYTHON),
        (["tool-cache/CACHEDIR.TAG"], "tool-cache", Ecosystem.GENERIC),
    ],
)
def test_recognised_artifacts(tmp_path: Path, files: list[str], candidate: str, ecosystem: Ecosystem) -> None:
    make(tmp_path, *files)
    rule = match(tmp_path / candidate)
    assert rule is not None
    assert rule.ecosystem is ecosystem


@pytest.mark.parametrize(
    ("files", "candidate"),
    [
        (["node_modules/a/index.js"], "node_modules"),
        (["target/report.pdf"], "target"),
        (["build/photo.jpg"], "build"),
        (["bin/script.sh"], "bin"),
        (["dist/archive.zip"], "dist"),
        (["venv/notes.txt"], "venv"),
        (["src/main.py"], "src"),
    ],
)
def test_folders_without_project_markers_are_left_alone(tmp_path: Path, files: list[str], candidate: str) -> None:
    make(tmp_path, *files)
    assert match(tmp_path / candidate) is None
