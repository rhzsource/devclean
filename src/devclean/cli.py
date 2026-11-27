from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from pathlib import Path

from devclean import __version__
from devclean.cleaner import clean
from devclean.rules import Ecosystem
from devclean.scanner import Artifact, scan
from devclean.units import format_age, format_size, parse_age

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2

SORT_KEYS: dict[str, Callable[[Artifact], object]] = {
    "size": lambda a: -a.size,
    "idle": lambda a: a.last_activity,
    "path": lambda a: str(a.path).lower(),
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devclean",
        description="Find and remove dependency folders, caches and build output left behind by your projects.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("path", type=Path, nargs="?", default=Path.cwd(), help="directory to search (default: current)")
    common.add_argument(
        "--older-than",
        dest="idle_for",
        type=_age,
        metavar="AGE",
        help="only projects untouched for at least AGE, e.g. 30d, 6w, 3m, 1y",
    )
    common.add_argument(
        "--only",
        type=_ecosystems,
        metavar="KINDS",
        help=f"comma-separated ecosystems: {', '.join(Ecosystem)}",
    )
    common.add_argument("--sort", choices=list(SORT_KEYS), default="size", help="sort order (default: %(default)s)")

    commands.add_parser("scan", parents=[common], help="list what can be removed")

    remove = commands.add_parser("clean", parents=[common], help="remove what scan finds")
    remove.add_argument("-n", "--dry-run", action="store_true", help="show what would be removed")
    remove.add_argument("-y", "--yes", action="store_true", help="do not ask for confirmation")

    return parser


def main(argv: Sequence[str] | None = None, *, now: datetime | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.path.expanduser().resolve()

    if not root.is_dir():
        print(f"devclean: not a directory: {args.path}", file=sys.stderr)
        return EXIT_USAGE

    now = now or datetime.now()
    artifacts = scan(root, ecosystems=args.only, idle_for=args.idle_for, now=now)
    artifacts.sort(key=SORT_KEYS[args.sort])

    if not artifacts:
        print("Nothing to clean.")
        return EXIT_OK

    _print_table(root, artifacts, now)
    total = format_size(sum(a.size for a in artifacts))

    if args.command == "scan":
        print(f"\n{_items(len(artifacts))}, {total} reclaimable.")
        return EXIT_OK

    if args.dry_run:
        print(f"\nWould remove {_items(len(artifacts))} and free {total}.")
        return EXIT_OK

    if not args.yes and not _confirm(f"\nRemove {_items(len(artifacts))} and free {total}? [y/N] "):
        print("Aborted.")
        return EXIT_OK

    result = clean(artifacts)
    for artifact, reason in result.failed:
        print(f"failed {_rel(root, artifact.path)}: {reason}", file=sys.stderr)

    print(f"Freed {format_size(result.freed)}.")
    return EXIT_ERROR if result.failed else EXIT_OK


def _print_table(root: Path, artifacts: list[Artifact], now: datetime) -> None:
    rows = [
        (format_size(a.size), format_age(a.idle(now)), a.ecosystem.value, _rel(root, a.path))
        for a in artifacts
    ]
    header = ("SIZE", "IDLE", "KIND", "PATH")
    widths = [max(len(row[i]) for row in [header, *rows]) for i in range(3)]

    for size, idle, kind, path in [header, *rows]:
        print(f"{size:>{widths[0]}}  {idle:>{widths[1]}}  {kind:<{widths[2]}}  {path}")


def _confirm(prompt: str) -> bool:
    try:
        return input(prompt).strip().lower() in {"y", "yes"}
    except EOFError:
        return False


def _age(text: str) -> timedelta:
    try:
        return parse_age(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def _ecosystems(text: str) -> frozenset[Ecosystem]:
    selected = set()
    for name in filter(None, (part.strip().lower() for part in text.split(","))):
        try:
            selected.add(Ecosystem(name))
        except ValueError as exc:
            raise argparse.ArgumentTypeError(
                f"unknown ecosystem '{name}', choose from: {', '.join(Ecosystem)}"
            ) from exc
    if not selected:
        raise argparse.ArgumentTypeError("no ecosystems given")
    return frozenset(selected)


def _rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _items(count: int) -> str:
    return f"{count} item" if count == 1 else f"{count} items"
