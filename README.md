# devclean

[![CI](https://github.com/rhzsource/devclean/actions/workflows/ci.yml/badge.svg)](https://github.com/rhzsource/devclean/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Every project you ever cloned or started leaves something behind: `node_modules`, virtualenvs, `target/`, `bin/` and `obj/`, caches. They are all regenerable, and together they quietly eat tens of gigabytes.

`devclean` finds them across all your projects at once, shows how much space each one takes and how long the project has been idle, and removes them when you say so.

```text
$ devclean scan ~/code --older-than 3m
    SIZE  IDLE  KIND    PATH
  2.1 GB   1y   rust    old-game/target
812.4 MB  8mo   node    shop-frontend/node_modules
640.0 MB  5mo   dotnet  invoice-tool/bin
211.7 MB  4mo   python  scraper/.venv

4 items, 3.7 GB reclaimable.

$ devclean clean ~/code --older-than 3m
...
Remove 4 items and free 3.7 GB? [y/N] y
Freed 3.7 GB.
```

No dependencies beyond the Python standard library.

## Why it's safe

A folder is only treated as disposable when the project around it proves it is. A directory called `build` or `bin` is everywhere, so the name alone is never enough:

| Removed | Only when |
| --- | --- |
| `node_modules`, `.next`, `.nuxt`, `.svelte-kit`, `.parcel-cache`, `.turbo` | `package.json` sits next to it |
| `build`, `dist` | next to `package.json`, `pyproject.toml`, `setup.py` / `setup.cfg`, or a Gradle build file |
| any virtualenv (`.venv`, `venv`, `env`, any name) | it contains `pyvenv.cfg` |
| `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache` | always (pure caches) |
| `.tox`, `.nox`, `*.egg-info` | next to a Python project file |
| `target` | next to `Cargo.toml` (Rust) or `pom.xml` (Maven) |
| `.gradle`, `build` | next to `build.gradle(.kts)` or `settings.gradle(.kts)` |
| `bin`, `obj` | next to a `.csproj`, `.fsproj` or `.vbproj` |
| any folder | it contains a [`CACHEDIR.TAG`](https://bford.info/cachedir/) |

On top of that:

- `clean` always shows the full list and asks before deleting, unless you pass `--yes`.
- `--dry-run` shows exactly what would go, without touching anything.
- Symlinks and junctions are never followed, and `.git` directories are never entered.
- Idle time is measured from your project's own files and ignores everything inside the artifacts, so a stale cache can't make a project look active.

## Installation

Requires Python 3.11 or newer.

```bash
git clone https://github.com/rhzsource/devclean.git
cd devclean
pip install .
```

## Usage

```text
devclean scan  [PATH] [--older-than AGE] [--only KINDS] [--sort {size,idle,path}]
devclean clean [PATH] [--older-than AGE] [--only KINDS] [--sort {size,idle,path}] [-n] [-y]
```

`PATH` defaults to the current directory.

| Option | Description |
| --- | --- |
| `--older-than AGE` | Only include projects untouched for at least `AGE`: `30d`, `6w`, `3m`, `1y`. |
| `--only KINDS` | Comma-separated ecosystems: `node`, `python`, `rust`, `jvm`, `dotnet`, `generic`. |
| `--sort` | `size` (largest first, default), `idle` (longest idle first) or `path`. |
| `-n`, `--dry-run` | `clean` only: show what would be removed. |
| `-y`, `--yes` | `clean` only: skip the confirmation prompt. |

Exit codes: `0` success, `1` some folders could not be removed, `2` invalid usage.

### Examples

```bash
devclean scan ~/code
devclean scan ~/code --only node --sort idle
devclean clean ~/code --older-than 6m --dry-run
devclean clean . --only python --yes
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE)
