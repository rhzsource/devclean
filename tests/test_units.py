from datetime import timedelta

import pytest

from devclean.units import format_age, format_size, parse_age


@pytest.mark.parametrize(
    ("text", "days"),
    [("30d", 30), ("2w", 14), ("3m", 90), ("3mo", 90), ("1y", 365), (" 10 D ", 10)],
)
def test_parse_age(text: str, days: int) -> None:
    assert parse_age(text) == timedelta(days=days)


@pytest.mark.parametrize("text", ["", "30", "d", "1.5w", "3h", "-1d"])
def test_parse_age_rejects_garbage(text: str) -> None:
    with pytest.raises(ValueError):
        parse_age(text)


@pytest.mark.parametrize(
    ("size", "expected"),
    [(0, "0 B"), (1023, "1023 B"), (1024, "1.0 KB"), (1536, "1.5 KB"), (5 * 1024**3, "5.0 GB"), (3 * 1024**5, "3072.0 TB")],
)
def test_format_size(size: int, expected: str) -> None:
    assert format_size(size) == expected


@pytest.mark.parametrize(
    ("days", "expected"),
    [(0, "today"), (3, "3d"), (20, "2w"), (90, "3mo"), (800, "2y")],
)
def test_format_age(days: int, expected: str) -> None:
    assert format_age(timedelta(days=days)) == expected
