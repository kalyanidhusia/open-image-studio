"""Call the R renderers. Jobs are passed as a JSON file so any text (Hindi included) survives intact."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .config import R_DIR
from .media import MediaError


def _rscript(cfg: dict) -> str:
    exe = cfg.get("rscript", "Rscript")
    found = shutil.which(exe)
    if not found:
        raise MediaError(f"Rscript not found ('{exe}'). Activate the env: conda activate ois-motion")
    return found


def _call(cfg: dict, script: str, job: dict, job_file: Path, what: str) -> None:
    job_file.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    proc = subprocess.run([_rscript(cfg), "--vanilla", str(R_DIR / script), str(job_file)],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or proc.stdout).strip().splitlines()[-30:])
        raise MediaError(f"{what} failed in R ({script}).\nJob: {job_file}\n{tail}")


def render_scene(cfg: dict, *, scene_file: Path, episode_dir: Path, lang: str, seconds: float,
                 txt: dict, brand: dict, out: Path, job_file: Path) -> Path:
    job = {
        "scene": str(scene_file),
        "episode_dir": str(episode_dir),
        "lang": lang,
        "seconds": seconds,
        "fps": brand["video"]["fps"],
        "txt": txt,
        "brand": brand,
        "out": str(out),
    }
    _call(cfg, "render_scene.R", job, job_file, f"Scene {scene_file.name}")
    if not out.exists():
        raise MediaError(f"R finished but did not write {out}")
    return out


def render_cards(cfg: dict, *, cards: list[dict], brand: dict, job_file: Path, report: Path | None = None) -> None:
    """cards: [{file, kind: brand|header|caption|title|guides, lang, text|title|subtitle}]"""
    job = {"brand": brand, "cards": cards, "report": str(report) if report else None}
    _call(cfg, "render_cards.R", job, job_file, "Text cards")
    missing = [c["file"] for c in cards if not Path(c["file"]).exists()]
    if missing:
        raise MediaError(f"R did not write {len(missing)} card(s), e.g. {missing[0]}")
