"""Voice backends. Each turns one sentence into a WAV file.

piper    free local neural TTS (default, anyone can use it)
command  any CLI you have, e.g. your own cloned voice from ai-twin
silent   no audio; duration estimated from text length (fast drafts, CI, captions-only videos)
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from .config import resolve
from .media import MediaError, silence, to_wav

WORDS_PER_SEC = {"en": 2.6, "hi": 2.4}


def estimate_seconds(text: str, lang: str) -> float:
    words = max(1, len(text.split()))
    return round(words / WORDS_PER_SEC.get(lang, 2.5) + 0.3, 2)


class Voice:
    def __init__(self, cfg: dict, backend: str | None = None):
        self.cfg = cfg["voice"]
        self.backend = backend or self.cfg.get("backend", "piper")
        if self.backend not in ("piper", "command", "silent"):
            raise SystemExit(f"Unknown voice backend '{self.backend}' (piper | command | silent)")

    def describe(self, lang: str) -> str:
        if self.backend == "piper":
            return f"piper:{self.cfg['piper']['voices'].get(lang)}"
        return self.backend

    def say(self, text: str, lang: str, out: Path) -> Path:
        """Write a 48 kHz mono WAV of `text` to `out`."""
        raw = out.with_name(out.stem + ".raw.wav")
        if self.backend == "silent":
            return silence(estimate_seconds(text, lang), out)
        if self.backend == "piper":
            self._piper(text, lang, raw)
        else:
            self._command(text, lang, raw)
        if not raw.exists() or raw.stat().st_size < 100:
            raise MediaError(f"Voice backend '{self.backend}' produced no audio for: {text[:60]}")
        return to_wav(raw, out)

    # -- piper ----------------------------------------------------------------
    def _piper(self, text: str, lang: str, out: Path) -> None:
        import importlib.util

        if importlib.util.find_spec("piper") is None:
            raise MediaError("piper-tts is not installed in this env. Run: pip install piper-tts\n"
                             "(or draft without audio: --voice silent)")
        pc = self.cfg["piper"]
        voice = pc["voices"].get(lang)
        if not voice:
            raise SystemExit(f"No Piper voice configured for '{lang}' (voice.piper.voices.{lang})")
        data_dir = resolve(pc.get("data_dir", "voices"))
        data_dir.mkdir(parents=True, exist_ok=True)
        if not (data_dir / f"{voice}.onnx").exists():
            print(f"  downloading Piper voice {voice} (one time) ...", flush=True)
            dl = subprocess.run([sys.executable, "-m", "piper.download_voices", voice, "--data-dir", str(data_dir)],
                                capture_output=True, text=True)
            if dl.returncode != 0:
                raise MediaError(
                    f"Could not download Piper voice '{voice}'. Is piper-tts installed "
                    f"(pip install piper-tts) and the name right?\n{dl.stderr[-800:]}"
                )
        cmd = [sys.executable, "-m", "piper", "-m", voice, "--data-dir", str(data_dir), "-f", str(out)]
        if pc.get("length_scale"):
            cmd += ["--length-scale", str(pc["length_scale"])]
        proc = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            raise MediaError(f"Piper failed:\n{proc.stderr[-800:]}")

    # -- command --------------------------------------------------------------
    def _command(self, text: str, lang: str, out: Path) -> None:
        template = self.cfg.get("command", {}).get("template", "")
        if not template or "/path/to/" in template:
            raise SystemExit("Set voice.command.template in motion/config.local.yaml first.")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(text)
            text_file = fh.name
        q = shlex.quote if os.name != "nt" else (lambda s: f'"{s}"')
        cmd = template.format(text_file=q(text_file), out=q(str(out)), lang=lang)
        proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        Path(text_file).unlink(missing_ok=True)
        if proc.returncode != 0:
            raise MediaError(f"Voice command failed:\n{cmd}\n{proc.stderr[-800:]}")
