"""Thin FFmpeg helpers (no Python media libraries needed)."""

from __future__ import annotations

import functools
import shutil
import subprocess
from pathlib import Path

SR = 48000  # all audio is normalised to 48 kHz mono PCM before mixing


class MediaError(RuntimeError):
    pass


def run(cmd: list[str], what: str = "") -> subprocess.CompletedProcess:
    proc = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or proc.stdout).strip().splitlines()[-25:])
        raise MediaError(f"{what or cmd[0]} failed (exit {proc.returncode}):\n{tail}")
    return proc


def need(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise MediaError(f"'{tool}' not found. Activate the env: conda activate ois-motion")
    return path


def ffmpeg(*args: str | Path, what: str = "ffmpeg") -> None:
    run([need("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], what)


def duration(path: Path) -> float:
    out = run(
        [need("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        "ffprobe",
    ).stdout.strip()
    return float(out)


def silence(seconds: float, out: Path) -> Path:
    ffmpeg("-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono", "-t", f"{max(seconds, 0.01):.3f}",
           "-c:a", "pcm_s16le", out, what="silence")
    return out


def to_wav(src: Path, out: Path) -> Path:
    ffmpeg("-i", src, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", out, what="audio convert")
    return out


def concat_wavs(parts: list[Path], out: Path) -> Path:
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
    ffmpeg("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out, what="audio concat")
    return out


@functools.lru_cache(maxsize=1)
def h264_args() -> tuple[str, ...]:
    """Best available H.264 encoder (libx264 > Apple VideoToolbox > OpenH264 > MPEG-4)."""
    enc = run([need("ffmpeg"), "-hide_banner", "-encoders"], "ffmpeg -encoders").stdout
    if " libx264 " in enc:
        return ("-c:v", "libx264", "-preset", "medium", "-crf", "18")
    if "h264_videotoolbox" in enc:
        return ("-c:v", "h264_videotoolbox", "-b:v", "10M")
    if "libopenh264" in enc:
        return ("-c:v", "libopenh264", "-b:v", "10M")
    return ("-c:v", "mpeg4", "-q:v", "2")
