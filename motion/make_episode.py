"""Build an explainer episode into a ready-to-post 1080x1920 video.

    conda activate ois-motion
    python motion/make_episode.py pca                      # English + Hindi, Piper voice
    python motion/make_episode.py pca --lang en            # one language
    python motion/make_episode.py pca --voice silent       # fast draft, no TTS
    python motion/make_episode.py pca --voice command      # your own voice (see config.example.yaml)
    python motion/make_episode.py pca --scenes s03_spin    # preview one scene
    python motion/make_episode.py pca --cover ../outputs/2026-11-27/fox.png
    python motion/make_episode.py pca --show-boxes --voice silent   # see the layout zones
    python motion/make_episode.py --list

Outputs land in motion/output/: <id>_<lang>.mp4, .srt, _cover.jpg, .episode.json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from motionkit.config import EPISODES_DIR, load_episode  # noqa: E402
from motionkit.media import MediaError  # noqa: E402
from motionkit.pipeline import BuildOptions, build_episode  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Open Image Studio - Motion: build an explainer episode")
    ap.add_argument("episode", nargs="?", help="episode folder name in motion/episodes, or a path")
    ap.add_argument("--lang", nargs="+", help="languages to build (default: all in episode.yaml)")
    ap.add_argument("--voice", choices=["piper", "command", "silent"], help="override voice backend")
    ap.add_argument("--cover", help="image to use as a 2.5 s intro with the title")
    ap.add_argument("--scenes", nargs="+", help="only these scene ids (preview)")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--no-brand", action="store_true", help="omit the brand bar")
    ap.add_argument("--show-boxes", action="store_true",
                    help="draw the layout zones on the video (writes <id>_<lang>_boxes.mp4)")
    ap.add_argument("--force", action="store_true", help="re-render everything, ignore caches")
    ap.add_argument("--config", help="extra config YAML (overrides config.local.yaml)")
    ap.add_argument("--brand", help="alternative brand.yaml")
    ap.add_argument("--list", action="store_true", help="list episodes")
    args = ap.parse_args()

    if args.list or not args.episode:
        print("Episodes:")
        for d in sorted(EPISODES_DIR.iterdir()):
            if d.is_dir() and not d.name.startswith("_") and (d / "episode.yaml").exists():
                ep, _ = load_episode(d.name)
                langs = ", ".join(ep.get("languages", ["en"]))
                print(f"  {d.name:16s} {len(ep['scenes'])} scenes  [{langs}]  {ep['title'].get('en', ep['title']) if isinstance(ep['title'], dict) else ep['title']}")
        if not args.episode:
            print("\nUsage: python motion/make_episode.py <episode> [--lang en hi] [--voice silent]")
        return 0

    cover = str(Path(args.cover).expanduser().resolve()) if args.cover else None
    opts = BuildOptions(langs=args.lang, voice=args.voice, cover=cover, scenes=args.scenes,
                        captions=not args.no_captions, brand_bar=not args.no_brand, force=args.force,
                        show_boxes=args.show_boxes,
                        config=args.config, brand=args.brand)
    try:
        outs = build_episode(args.episode, opts)
    except MediaError as exc:
        print(f"\nERROR: {exc}\n\nTip: python motion/doctor.py checks your setup.", file=sys.stderr)
        return 1
    print("\nFinished:")
    for o in outs:
        print(f"  {o}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
