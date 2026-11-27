from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from devclean.rules import VCS_DIRS, Ecosystem, Rule, match


@dataclass(frozen=True)
class Artifact:
    path: Path
    rule: Rule
    size: int
    last_activity: datetime

    @property
    def ecosystem(self) -> Ecosystem:
        return self.rule.ecosystem

    def idle(self, now: datetime) -> timedelta:
        return max(now - self.last_activity, timedelta(0))


def scan(
    root: Path,
    *,
    ecosystems: frozenset[Ecosystem] | None = None,
    idle_for: timedelta | None = None,
    now: datetime | None = None,
) -> list[Artifact]:
    now = now or datetime.now()
    activity_cache: dict[Path, datetime] = {}
    artifacts: list[Artifact] = []

    for path, rule in _find(root, ecosystems):
        project = path.parent
        if project not in activity_cache:
            activity_cache[project] = _last_activity(project)
        last_activity = activity_cache[project]

        if idle_for is not None and now - last_activity < idle_for:
            continue
        artifacts.append(Artifact(path, rule, directory_size(path), last_activity))

    return artifacts


def _find(root: Path, ecosystems: frozenset[Ecosystem] | None) -> Iterator[tuple[Path, Rule]]:
    pending = [root]
    while pending:
        directory = pending.pop()
        entries = _subdirectories(directory)
        if entries is None:
            continue
        names, subdirs = entries
        for subdir in sorted(subdirs):
            if subdir.name in VCS_DIRS:
                continue
            rule = match(subdir, siblings=names)
            if rule is None:
                pending.append(subdir)
            elif ecosystems is None or rule.ecosystem in ecosystems:
                yield subdir, rule


def _subdirectories(directory: Path) -> tuple[list[str], list[Path]] | None:
    try:
        with os.scandir(directory) as it:
            entries = list(it)
    except OSError:
        return None

    names = [entry.name for entry in entries]
    subdirs = [Path(entry.path) for entry in entries if _is_real_dir(entry)]
    return names, subdirs


def _is_real_dir(entry: os.DirEntry[str]) -> bool:
    try:
        return entry.is_dir(follow_symlinks=False) and not entry.is_junction()
    except AttributeError:
        return entry.is_dir(follow_symlinks=False)
    except OSError:
        return False


def directory_size(path: Path) -> int:
    total = 0
    pending = [path]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(Path(entry.path))
                        else:
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def _last_activity(project: Path) -> datetime:
    newest = 0.0
    pending = [project]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as it:
                entries = list(it)
        except OSError:
            continue

        names = [entry.name for entry in entries]
        for entry in entries:
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    child = Path(entry.path)
                    if entry.name in VCS_DIRS or match(child, siblings=names) is not None:
                        continue
                    pending.append(child)
                else:
                    newest = max(newest, entry.stat(follow_symlinks=False).st_mtime)
            except OSError:
                continue

    return datetime.fromtimestamp(newest or _mtime(project))


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0
