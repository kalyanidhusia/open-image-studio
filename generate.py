"""Command-line generation.

Examples
    python generate.py "a lighthouse in a storm, oil painting"
    python generate.py "product shot of a ceramic mug" --style product --aspect "4:3 landscape" -n 4
    python generate.py "poster that says 'OPEN SCIENCE DAY'" --model qwen-image --seed 42
    python generate.py --list
    python generate.py --prompts-file prompts.txt --model sdxl      # one prompt per line
"""

from __future__ import annotations

import argparse
import sys

from studio.engine import ASPECT_RATIOS, MEMORY_MODES, ImageEngine, default_model_key, load_models, load_styles


def main() -> int:
    models, styles = load_models(), load_styles()
    ap = argparse.ArgumentParser(description="Open Image Studio CLI")
    ap.add_argument("prompt", nargs="?", help="text prompt")
    ap.add_argument("--model", "-m", default=default_model_key(), choices=list(models))
    ap.add_argument("--style", "-s", default="none", choices=list(styles))
    ap.add_argument("--aspect", "-a", default="1:1 square", choices=list(ASPECT_RATIOS))
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--steps", type=int)
    ap.add_argument("--guidance", type=float)
    ap.add_argument("--negative", default="")
    ap.add_argument("--seed", type=int, default=-1)
    ap.add_argument("-n", "--count", type=int, default=1)
    ap.add_argument("--memory", default="auto", choices=MEMORY_MODES)
    ap.add_argument("--out", help="output folder (default outputs/<date>)")
    ap.add_argument("--prompts-file", help="text file, one prompt per line")
    ap.add_argument("--list", action="store_true", help="list models and styles")
    args = ap.parse_args()

    if args.list:
        print("Models:")
        for k, m in models.items():
            flag = "" if m.get("commercial_use") else "  [non-commercial]"
            print(f"  {k:16s} ~{m['vram_gb']:>3} GB  {m['license']}{flag}")
        print("\nStyles:", ", ".join(styles))
        print("Aspects:", ", ".join(ASPECT_RATIOS))
        return 0

    prompts: list[str] = []
    if args.prompts_file:
        with open(args.prompts_file, encoding="utf-8") as fh:
            prompts = [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]
    elif args.prompt:
        prompts = [args.prompt]
    else:
        ap.error("give a prompt, --prompts-file, or --list")

    engine = ImageEngine()
    print(engine.load(args.model, args.memory))
    for p in prompts:
        for r in engine.generate(
            prompt=p, model_key=args.model, negative_prompt=args.negative, style=args.style,
            aspect=args.aspect, width=args.width, height=args.height, steps=args.steps,
            guidance=args.guidance, seed=args.seed, count=args.count, memory_mode=args.memory,
            output_dir=args.out,
        ):
            print(f"[{r.seconds:>6.1f}s] seed={r.seed}  {r.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
