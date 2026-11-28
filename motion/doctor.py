"""Check the motion setup: FFmpeg, R packages, fonts (incl. Devanagari) and voices.

    conda activate ois-motion
    python motion/doctor.py
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motionkit.config import load_brand, load_config, resolve  # noqa: E402

OK, WARN, BAD = "[ ok ]", "[warn]", "[FAIL]"
R_PKGS = ["ggplot2", "gganimate", "av", "tweenr", "transformr", "ragg", "systemfonts",
          "textshaping", "jsonlite", "ggrepel", "ggridges"]


def main() -> int:
    bad = 0
    cfg, brand = load_config(), load_brand()
    print(f"Python  {sys.version.split()[0]}  ({sys.executable})")
    if "ois-motion" not in sys.executable:
        print(f"{WARN} not inside the 'ois-motion' env -> conda activate ois-motion")

    # FFmpeg
    for tool in ("ffmpeg", "ffprobe"):
        p = shutil.which(tool)
        print(f"{OK if p else BAD} {tool:10s} {p or 'MISSING'}")
        bad += not p
    if shutil.which("ffmpeg"):
        from motionkit.media import h264_args
        enc = h264_args()[1]
        print(f"{OK if enc != 'mpeg4' else WARN} encoder    {enc}")

    # R
    rs = shutil.which(cfg.get("rscript", "Rscript"))
    print(f"{OK if rs else BAD} Rscript    {rs or 'MISSING'}")
    if rs:
        fams = json.dumps(brand["fonts"])
        code = (
            "pk <- c(%s); ok <- vapply(pk, requireNamespace, logical(1), quietly=TRUE);"
            "cat(paste0(ifelse(ok,'OK ','NO '), pk, collapse='\\n'), '\\n');"
            "if (requireNamespace('systemfonts', quietly=TRUE) && requireNamespace('jsonlite', quietly=TRUE)) {"
            " f <- jsonlite::fromJSON('%s'); av <- unique(systemfonts::system_fonts()$family);"
            " for (l in names(f)) { hit <- intersect(f[[l]], av);"
            " cat('FONT', l, if (length(hit)) hit[1] else 'NONE', '\\n') } }"
        ) % (", ".join(f'"{p}"' for p in R_PKGS), fams.replace("'", "\\'"))
        proc = subprocess.run([rs, "--vanilla", "-e", code], capture_output=True, text=True)
        out = proc.stdout + proc.stderr
        for line in out.splitlines():
            if line.startswith(("OK ", "NO ")):
                status, pkg = line.split(maxsplit=1)
                print(f"{OK if status == 'OK' else BAD} R::{pkg.strip()}")
                bad += status != "OK"
            elif line.startswith("FONT"):
                _, lang, fam = line.split(maxsplit=2)
                fam = fam.strip()
                ok = fam != "NONE"
                print(f"{OK if ok else WARN} font [{lang}]  {fam if ok else 'none of brand.yaml fonts installed'}")
                if not ok and lang == "hi":
                    print("       Hindi text needs a Devanagari font. macOS: built in (Kohinoor Devanagari);"
                          " Linux: sudo apt install fonts-noto-core; Windows: Nirmala UI.")

    # Voices
    backend = cfg["voice"]["backend"]
    print(f"\nVoice backend: {backend}")
    has_piper = importlib.util.find_spec("piper") is not None
    print(f"{OK if has_piper else (BAD if backend == 'piper' else WARN)} piper-tts  "
          f"{'installed' if has_piper else 'missing -> pip install piper-tts'}")
    bad += (not has_piper) and backend == "piper"
    data_dir = resolve(cfg["voice"]["piper"].get("data_dir", "voices"))
    for lang, v in cfg["voice"]["piper"]["voices"].items():
        have = (data_dir / f"{v}.onnx").exists()
        print(f"{OK if have else WARN} voice [{lang}] {v}  {'downloaded' if have else '(downloads on first use)'}")

    print("\n" + ("All good. Try: python motion/make_episode.py pca --lang en"
                  if not bad else f"{bad} problem(s). Fix: conda env update -n ois-motion -f motion/environment.yml"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
