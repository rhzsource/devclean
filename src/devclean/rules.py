from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class Ecosystem(StrEnum):
    NODE = "node"
    PYTHON = "python"
    RUST = "rust"
    JVM = "jvm"
    DOTNET = "dotnet"
    GENERIC = "generic"


@dataclass(frozen=True)
class Rule:
    pattern: str
    ecosystem: Ecosystem
    beside: tuple[str, ...] = ()
    inside: tuple[str, ...] = ()

    def matches(self, path: Path, siblings: _Listing, children: _Listing) -> bool:
        if not fnmatch.fnmatchcase(path.name, self.pattern):
            return False
        if self.beside and not siblings.contains_any(self.beside):
            return False
        if self.inside and not children.contains_any(self.inside):
            return False
        return True


class _Listing:
    def __init__(self, directory: Path, names: list[str] | None = None) -> None:
        self._directory = directory
        self._names = names

    @property
    def names(self) -> list[str]:
        if self._names is None:
            try:
                self._names = os.listdir(self._directory)
            except OSError:
                self._names = []
        return self._names

    def contains_any(self, patterns: tuple[str, ...]) -> bool:
        return any(fnmatch.filter(self.names, pattern) for pattern in patterns)


NODE_PROJECT = ("package.json",)
PYTHON_PROJECT = ("pyproject.toml", "setup.py", "setup.cfg")
GRADLE_PROJECT = ("build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts")
DOTNET_PROJECT = ("*.csproj", "*.fsproj", "*.vbproj")

RULES: tuple[Rule, ...] = (
    Rule("node_modules", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule(".next", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule(".nuxt", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule(".svelte-kit", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule(".parcel-cache", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule(".turbo", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule("*", Ecosystem.PYTHON, inside=("pyvenv.cfg",)),
    Rule("__pycache__", Ecosystem.PYTHON),
    Rule(".pytest_cache", Ecosystem.PYTHON),
    Rule(".mypy_cache", Ecosystem.PYTHON),
    Rule(".ruff_cache", Ecosystem.PYTHON),
    Rule(".tox", Ecosystem.PYTHON, beside=(*PYTHON_PROJECT, "tox.ini")),
    Rule(".nox", Ecosystem.PYTHON, beside=(*PYTHON_PROJECT, "noxfile.py")),
    Rule("*.egg-info", Ecosystem.PYTHON, beside=PYTHON_PROJECT),
    Rule("target", Ecosystem.RUST, beside=("Cargo.toml",)),
    Rule("target", Ecosystem.JVM, beside=("pom.xml",)),
    Rule(".gradle", Ecosystem.JVM, beside=GRADLE_PROJECT),
    Rule("build", Ecosystem.JVM, beside=GRADLE_PROJECT),
    Rule("bin", Ecosystem.DOTNET, beside=DOTNET_PROJECT),
    Rule("obj", Ecosystem.DOTNET, beside=DOTNET_PROJECT),
    Rule("build", Ecosystem.PYTHON, beside=PYTHON_PROJECT),
    Rule("dist", Ecosystem.PYTHON, beside=PYTHON_PROJECT),
    Rule("build", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule("dist", Ecosystem.NODE, beside=NODE_PROJECT),
    Rule("*", Ecosystem.GENERIC, inside=("CACHEDIR.TAG",)),
)

VCS_DIRS = frozenset({".git", ".hg", ".svn"})


def match(path: Path, siblings: list[str] | None = None) -> Rule | None:
    sibling_listing = _Listing(path.parent, siblings)
    child_listing = _Listing(path)
    for rule in RULES:
        if rule.matches(path, sibling_listing, child_listing):
            return rule
    return None
