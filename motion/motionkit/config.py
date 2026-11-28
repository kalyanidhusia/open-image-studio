"""Load brand, config and episode files. Paths are resolved relative to the motion/ folder,
so the folder works the same inside Open Image Studio or copied anywhere on its own."""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import yaml

MOTION_DIR = Path(__file__).resolve().parent.parent
EPISODES_DIR = MOTION_DIR / "episodes"
R_DIR = MOTION_DIR / "R"
BUILD_DIR = MOTION_DIR / "build"
OUTPUT_DIR = MOTION_DIR / "output"


def _read(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def resolve(p: str | Path) -> Path:
    p = Path(os.path.expanduser(str(p)))
    return p if p.is_absolute() else (MOTION_DIR / p)


def load_config(extra: str | Path | None = None) -> dict:
    cfg = _read(MOTION_DIR / "config.example.yaml")
    local = MOTION_DIR / "config.local.yaml"
    if local.exists():
        cfg = _merge(cfg, _read(local))
    if extra:
        cfg = _merge(cfg, _read(Path(extra)))
    if os.environ.get("MOTION_RSCRIPT"):
        cfg["rscript"] = os.environ["MOTION_RSCRIPT"]
    return cfg


def load_brand(path: str | Path | None = None) -> dict:
    return _read(Path(path) if path else MOTION_DIR / "brand.yaml")


def episode_dir(name_or_path: str) -> Path:
    p = Path(name_or_path)
    if p.is_dir():
        return p.resolve()
    d = EPISODES_DIR / name_or_path
    if not d.is_dir():
        found = sorted(x.name for x in EPISODES_DIR.iterdir() if x.is_dir() and not x.name.startswith("_"))
        raise SystemExit(f"No episode '{name_or_path}'. Available: {', '.join(found)}")
    return d


def load_episode(name_or_path: str) -> tuple[dict, Path]:
    d = episode_dir(name_or_path)
    ep = _read(d / "episode.yaml")
    for key in ("id", "title", "scenes"):
        if key not in ep:
            raise SystemExit(f"{d/'episode.yaml'} is missing '{key}'")
    return ep, d


def pick(value: Any, lang: str) -> Any:
    """Return value[lang] for per-language dicts, else the value itself."""
    if isinstance(value, dict) and lang in value:
        return value[lang]
    return value
