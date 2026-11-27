from __future__ import annotations

import re
from datetime import timedelta

_AGE = re.compile(r"^\s*(\d+)\s*(d|w|m|mo|y)\s*$", re.IGNORECASE)
_DAYS = {"d": 1, "w": 7, "m": 30, "mo": 30, "y": 365}
_SIZE_UNITS = ("B", "KB", "MB", "GB", "TB")


def parse_age(text: str) -> timedelta:
    found = _AGE.match(text)
    if found is None:
        raise ValueError(f"invalid age '{text}', expected e.g. 30d, 6w, 3m or 1y")
    amount, unit = int(found.group(1)), found.group(2).lower()
    return timedelta(days=amount * _DAYS[unit])


def format_size(size: int) -> str:
    value = float(size)
    for unit in _SIZE_UNITS:
        if value < 1024 or unit == _SIZE_UNITS[-1]:
            return f"{int(value)} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    raise AssertionError("unreachable")


def format_age(age: timedelta) -> str:
    days = age.days
    if days < 1:
        return "today"
    if days < 14:
        return f"{days}d"
    if days < 60:
        return f"{days // 7}w"
    if days < 365:
        return f"{days // 30}mo"
    return f"{days // 365}y"
