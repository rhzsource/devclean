from __future__ import annotations

import os
import shutil
import stat
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from devclean.scanner import Artifact


@dataclass
class CleanResult:
    removed: list[Artifact] = field(default_factory=list)
    failed: list[tuple[Artifact, str]] = field(default_factory=list)

    @property
    def freed(self) -> int:
        return sum(artifact.size for artifact in self.removed)


def clean(
    artifacts: Iterable[Artifact],
    on_progress: Callable[[Artifact], None] | None = None,
) -> CleanResult:
    result = CleanResult()
    for artifact in artifacts:
        try:
            remove_tree(artifact.path)
        except OSError as exc:
            result.failed.append((artifact, exc.strerror or str(exc)))
            continue
        result.removed.append(artifact)
        if on_progress is not None:
            on_progress(artifact)
    return result


def remove_tree(path: Path) -> None:
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_force_remove)
    else:
        shutil.rmtree(path, onerror=lambda func, target, _: _force_remove(func, target, None))


def _force_remove(func: Callable[[str], object], target: str, _: BaseException | None) -> None:
    os.chmod(target, stat.S_IWRITE)
    func(target)
