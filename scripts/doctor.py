"""Environment check: run this first after installing.

    python scripts/doctor.py
"""

from __future__ import annotations

import importlib
import platform
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

OK, WARN, BAD = "[ ok ]", "[warn]", "[FAIL]"


def version(mod: str) -> str | None:
    try:
        return getattr(importlib.import_module(mod), "__version__", "installed")
    except Exception:
        return None


def main() -> int:
    problems = 0
    print(f"Python      {sys.version.split()[0]}  ({platform.system()} {platform.machine()})")
    exe = sys.executable
    print(f"Interpreter {exe}")
    if "open-image-studio" not in exe:
        print(f"{WARN} Not running inside the 'open-image-studio' conda env. Run: conda activate open-image-studio")

    for mod in ["torch", "diffusers", "transformers", "accelerate", "gradio", "safetensors", "huggingface_hub", "yaml"]:
        v = version(mod)
        print(f"{OK if v else BAD} {mod:16s} {v or 'MISSING'}")
        problems += v is None
    if problems:
        print("\nMissing packages: conda env update -n open-image-studio -f environment.yml --prune")
        return 1

    import torch
    import diffusers
    from studio.engine import detect_device, load_models

    hw = detect_device()
    print(f"\nDevice      {hw['device']}  {hw['name']}" + (f"  {hw['vram_gb']} GB VRAM" if hw["vram_gb"] else ""))
    if hw["device"] == "cpu":
        cuda_build = getattr(torch.version, "cuda", None)
        print(f"{WARN} No GPU in use (torch CUDA build: {cuda_build}). Generation will be very slow.")
        if shutil.which("nvidia-smi"):
            print("       You have an NVIDIA driver but a CPU-only PyTorch. Fix (see docs/INSTALL.md):")
            print("       CONDA_OVERRIDE_CUDA=12.6 conda install -n open-image-studio -c conda-forge \"pytorch=*=cuda*\"")

    print(f"\nModel support in diffusers {diffusers.__version__}:")
    missing = []
    for key, m in load_models().items():
        cls = m.get("pipeline_class", "DiffusionPipeline")
        has = hasattr(diffusers, cls)
        fits = ""
        if hw["device"] == "cuda":
            fits = "full GPU" if hw["vram_gb"] >= m["vram_gb"] + 1.5 else "offload"
        elif hw["device"] == "mps":
            fits = "unified memory"
        print(f"{OK if has else WARN} {key:16s} {cls:28s} ~{m['vram_gb']:>3} GB  {fits}")
        if not has:
            missing.append(key)
    if missing:
        print(
            "\nSome pipelines need a newer diffusers than conda-forge currently ships.\n"
            "Try conda first:  conda update -n open-image-studio -c conda-forge diffusers\n"
            "If still missing, this is the ONE justified pip step (no other deps touched):\n"
            "  pip install --no-deps -U diffusers\n"
            "  # bleeding edge: pip install --no-deps -U git+https://github.com/huggingface/diffusers"
        )

    try:
        from huggingface_hub import whoami

        user = whoami().get("name")
        print(f"\n{OK} Hugging Face login: {user} (needed only for gated models)")
    except Exception:
        print(f"\n{WARN} Not logged in to Hugging Face. Only needed for gated models: hf auth login")

    print("\nAll set. Start the app with:  python app.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
