from __future__ import annotations

import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import pytest

NOW = datetime(2026, 6, 1, 12, 0)

Touch = Callable[..., Path]


@pytest.fixture
def touch(tmp_path: Path) -> Touch:
    def factory(relative: str, size: int = 10, modified: datetime | None = None) -> Path:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * size)
        stamp = (modified or NOW).timestamp()
        os.utime(path, (stamp, stamp))
        return path

    return factory


def found(root: Path, artifacts) -> dict[str, str]:
    return {a.path.relative_to(root).as_posix(): a.ecosystem.value for a in artifacts}
