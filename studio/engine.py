"""Core generation engine shared by the web app, CLI and notebook.

Design goals
- One model in memory at a time (switching frees the previous one).
- Picks the best device (CUDA > Apple MPS > CPU) and a memory mode that fits.
- Reproducible: every image saves its prompt, seed and settings into the PNG
  and into outputs/history.jsonl.
"""

from __future__ import annotations

import gc
import inspect
import json
import random
import re
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "configs"
OUTPUT_DIR = ROOT / "outputs"

# Aspect presets at a 1024 base; scaled per model and snapped to multiples of 64.
ASPECT_RATIOS: dict[str, tuple[int, int]] = {
    "1:1 square": (1024, 1024),
    "4:3 landscape": (1152, 896),
    "3:4 portrait": (896, 1152),
    "3:2 photo": (1216, 832),
    "2:3 photo portrait": (832, 1216),
    "16:9 widescreen": (1344, 768),
    "9:16 phone / story": (768, 1344),
    "21:9 cinematic": (1536, 640),
}

MEMORY_MODES = ["auto", "gpu", "model_offload", "sequential_offload", "cpu"]


# --------------------------------------------------------------------------- config

def _load_yaml(name: str) -> dict:
    with open(CONFIG_DIR / name, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_models() -> dict[str, dict]:
    return _load_yaml("models.yaml")["models"]


def default_model_key() -> str:
    return _load_yaml("models.yaml").get("default", next(iter(load_models())))


def load_styles() -> dict[str, dict]:
    return _load_yaml("styles.yaml")["styles"]


def apply_style(prompt: str, negative: str, style_key: str) -> tuple[str, str]:
    styles = load_styles()
    style = styles.get(style_key or "none", styles["none"])
    styled_prompt = style["prompt"].replace("{prompt}", prompt.strip())
    styled_negative = ", ".join(x for x in [negative.strip(), style.get("negative", "")] if x)
    return styled_prompt, styled_negative


def resolution_for(aspect: str, base_resolution: int = 1024) -> tuple[int, int]:
    w, h = ASPECT_RATIOS.get(aspect, (1024, 1024))
    scale = base_resolution / 1024
    snap = lambda v: max(256, int(round(v * scale / 64)) * 64)
    return snap(w), snap(h)


# --------------------------------------------------------------------------- hardware

def detect_device() -> dict[str, Any]:
    import torch

    info: dict[str, Any] = {"device": "cpu", "name": "CPU", "vram_gb": 0.0, "bf16": False}
    if torch.cuda.is_available():
        props = torch.cuda.get_device_properties(0)
        info.update(
            device="cuda",
            name=props.name,
            vram_gb=round(props.total_memory / 1024**3, 1),
            bf16=torch.cuda.is_bf16_supported(),
        )
    elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        info.update(device="mps", name="Apple Silicon (MPS)", bf16=True)
    return info


def _dtype_for(model_cfg: dict, device: str):
    import torch

    if device == "cpu":
        return torch.float32
    wanted = model_cfg.get("dtype", "bfloat16")
    if wanted == "bfloat16":
        if device == "cuda" and not torch.cuda.is_bf16_supported():
            return torch.float16  # older GPUs (pre-Ampere)
        return torch.bfloat16
    return torch.float16


def choose_memory_mode(model_cfg: dict, hw: dict, requested: str = "auto") -> str:
    if requested != "auto":
        return requested
    if hw["device"] == "cuda":
        need = float(model_cfg.get("vram_gb", 16))
        if hw["vram_gb"] >= need + 1.5:
            return "gpu"
        if hw["vram_gb"] >= 6:
            return "model_offload"
        return "sequential_offload"
    if hw["device"] == "mps":
        return "gpu"
    return "cpu"


# --------------------------------------------------------------------------- engine

@dataclass
class GenerationResult:
    path: str
    seed: int
    seconds: float
    settings: dict


class ImageEngine:
    def __init__(self) -> None:
        self.pipe = None
        self.model_key: str | None = None
        self.memory_mode: str | None = None
        self.hw: dict | None = None

    # ---- loading -----------------------------------------------------------
    def unload(self) -> None:
        if self.pipe is None:
            return
        self.pipe = None
        self.model_key = None
        gc.collect()
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            if getattr(torch, "mps", None) and torch.backends.mps.is_available():
                torch.mps.empty_cache()
        except Exception:
            pass

    def load(self, model_key: str, memory_mode: str = "auto") -> str:
        """Load a model (no-op if already loaded with the same mode). Returns a status line."""
        import diffusers

        models = load_models()
        if model_key not in models:
            raise ValueError(f"Unknown model '{model_key}'. Options: {', '.join(models)}")
        cfg = models[model_key]
        self.hw = self.hw or detect_device()
        mode = choose_memory_mode(cfg, self.hw, memory_mode)

        if self.pipe is not None and self.model_key == model_key and self.memory_mode == mode:
            return f"{cfg['name']} already loaded ({mode})."

        self.unload()
        device = self.hw["device"]
        dtype = _dtype_for(cfg, device)
        cls_name = cfg.get("pipeline_class", "DiffusionPipeline")
        cls = getattr(diffusers, cls_name, None)
        if cls is None:
            raise RuntimeError(
                f"Your diffusers ({diffusers.__version__}) has no {cls_name}. "
                "Run `python scripts/doctor.py` for the upgrade command."
            )

        load_kwargs = dict(cfg.get("load_kwargs") or {})
        if device == "cpu":
            load_kwargs.pop("variant", None)  # fp16 variant is pointless in float32
        try:
            pipe = cls.from_pretrained(cfg["repo"], torch_dtype=dtype, **load_kwargs)
        except Exception as exc:  # make the common failures readable
            msg = str(exc)
            if cfg.get("gated") or "gated" in msg.lower() or "401" in msg or "403" in msg:
                raise RuntimeError(
                    f"{cfg['repo']} is gated. Open https://huggingface.co/{cfg['repo']}, accept the "
                    "terms, then run `hf auth login` in this environment."
                ) from exc
            raise

        if mode == "gpu":
            pipe.to(device)
        elif mode == "model_offload":
            pipe.enable_model_cpu_offload()
        elif mode == "sequential_offload":
            pipe.enable_sequential_cpu_offload()
        else:
            pipe.to("cpu")

        # Cheap, quality-neutral memory savers.
        vae = getattr(pipe, "vae", None)
        for fn in ("enable_tiling", "enable_slicing"):
            if vae is not None and hasattr(vae, fn):
                try:
                    getattr(vae, fn)()
                except Exception:
                    pass
        if device in ("mps", "cpu") and hasattr(pipe, "enable_attention_slicing"):
            try:
                pipe.enable_attention_slicing()
            except Exception:
                pass
        try:
            pipe.set_progress_bar_config(disable=False)
        except Exception:
            pass

        self.pipe, self.model_key, self.memory_mode = pipe, model_key, mode
        return f"Loaded {cfg['name']} on {self.hw['name']} | mode: {mode} | dtype: {str(dtype).split('.')[-1]}"

    # ---- generation --------------------------------------------------------
    def _accepted(self) -> set[str] | None:
        params = inspect.signature(self.pipe.__call__).parameters
        if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
            return None  # accepts anything
        return set(params)

    def generate(
        self,
        prompt: str,
        model_key: str | None = None,
        negative_prompt: str = "",
        style: str = "none",
        aspect: str = "1:1 square",
        width: int | None = None,
        height: int | None = None,
        steps: int | None = None,
        guidance: float | None = None,
        seed: int = -1,
        count: int = 1,
        memory_mode: str = "auto",
        output_dir: str | Path | None = None,
    ) -> list[GenerationResult]:
        import torch
        from PIL.PngImagePlugin import PngInfo

        if not prompt or not prompt.strip():
            raise ValueError("Please enter a prompt.")
        model_key = model_key or self.model_key or default_model_key()
        self.load(model_key, memory_mode)
        cfg = load_models()[model_key]

        full_prompt, full_negative = apply_style(prompt, negative_prompt, style)
        if not (width and height):
            width, height = resolution_for(aspect, int(cfg.get("base_resolution", 1024)))
        steps = int(steps if steps is not None else cfg["steps"])
        guidance = float(guidance if guidance is not None else cfg["guidance"])
        base_seed = int(seed) if seed is not None and int(seed) >= 0 else random.randint(0, 2**31 - 1)

        out_dir = Path(output_dir) if output_dir else OUTPUT_DIR / datetime.now().strftime("%Y-%m-%d")
        out_dir.mkdir(parents=True, exist_ok=True)
        accepted = self._accepted()
        results: list[GenerationResult] = []

        for i in range(max(1, int(count))):
            img_seed = base_seed + i
            kwargs: dict[str, Any] = {
                "prompt": full_prompt,
                "width": width,
                "height": height,
                "num_inference_steps": steps,
                cfg.get("guidance_param", "guidance_scale"): guidance,
                # CPU generator => same seed gives the same image on any device/memory mode.
                "generator": torch.Generator("cpu").manual_seed(img_seed),
            }
            if cfg.get("supports_negative") and full_negative:
                kwargs["negative_prompt"] = full_negative
            elif cfg.get("guidance_param") == "true_cfg_scale":
                kwargs["negative_prompt"] = " "  # Qwen-Image needs one to enable CFG
            kwargs.update(cfg.get("call_kwargs") or {})
            if accepted is not None:
                kwargs = {k: v for k, v in kwargs.items() if k in accepted}

            t0 = time.time()
            with torch.inference_mode():
                image = self.pipe(**kwargs).images[0]
            secs = round(time.time() - t0, 2)

            settings = {
                "model": model_key,
                "repo": cfg["repo"],
                "license": cfg["license"],
                "prompt": prompt,
                "styled_prompt": full_prompt,
                "negative_prompt": kwargs.get("negative_prompt", ""),
                "style": style,
                "width": width,
                "height": height,
                "steps": steps,
                "guidance": guidance,
                "seed": img_seed,
                "memory_mode": self.memory_mode,
                "seconds": secs,
                "created": datetime.now().isoformat(timespec="seconds"),
            }
            meta = PngInfo()
            meta.add_text("parameters", json.dumps(settings, ensure_ascii=False))
            slug = re.sub(r"[^a-zA-Z0-9]+", "-", prompt.lower()).strip("-")[:40] or "image"
            path = out_dir / f"{datetime.now():%H%M%S}_{model_key}_{img_seed}_{slug}.png"
            image.save(path, pnginfo=meta)
            with open(OUTPUT_DIR / "history.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"path": str(path), **settings}, ensure_ascii=False) + "\n")
            results.append(GenerationResult(str(path), img_seed, secs, settings))

        return results


def read_png_settings(path: str | Path) -> dict:
    """Recover the exact settings used for an image made by this tool."""
    from PIL import Image

    with Image.open(path) as im:
        raw = im.info.get("parameters")
    return json.loads(raw) if raw else {}


__all__ = [
    "ASPECT_RATIOS",
    "MEMORY_MODES",
    "GenerationResult",
    "ImageEngine",
    "apply_style",
    "default_model_key",
    "detect_device",
    "load_models",
    "load_styles",
    "read_png_settings",
    "resolution_for",
]
