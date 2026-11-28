"""Start a new episode from the template.

    python motion/new_episode.py kmeans
    python motion/make_episode.py kmeans --voice silent      # quick draft
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "episodes" / "_template"


def main() -> int:
    if len(sys.argv) != 2 or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", sys.argv[1]):
        print("Usage: python motion/new_episode.py <name>   (lowercase letters, digits, - or _)")
        return 1
    name = sys.argv[1]
    dest = HERE / "episodes" / name
    if dest.exists():
        print(f"{dest} already exists.")
        return 1
    shutil.copytree(TEMPLATE, dest)
    ep = dest / "episode.yaml"
    ep.write_text(ep.read_text(encoding="utf-8").replace("id: template", f"id: {name}"), encoding="utf-8")
    print(f"Created {dest}\nEdit episode.yaml (narration + on-screen text) and scenes/*.R, then:\n"
          f"  python motion/make_episode.py {name} --voice silent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
