# Open Image Studio

**Free, private, ChatGPT-style image generation on your own computer.**
No subscription, no API keys, no uploads. It uses the best open-weight models
(Z-Image-Turbo, FLUX.2 [klein], Qwen-Image, FLUX.1, SDXL) through Hugging Face `diffusers`,
in a simple web UI, a command-line tool and a Jupyter notebook.

```
conda env create -f environment.yml
conda activate open-image-studio
python scripts/doctor.py      # checks your GPU and setup
python app.py                 # opens http://127.0.0.1:7860
```

> Full step-by-step setup for Windows, macOS and Linux: **[docs/INSTALL.md](docs/INSTALL.md)**

## Example

<p align="center">
  <img src="docs/assets/example-fox-cafe.jpg" alt="A photorealistic red fox reading a newspaper in a sunlit Paris cafe" width="360">
</p>

Made locally with this repo on a single GPU, at no cost. You can reproduce it exactly:

```bash
python generate.py "A red fox reading a newspaper in a sunlit Paris cafe, morning light" \
  --model z-image-turbo --style photoreal --aspect "9:16 phone / story" --seed 294532212
```

| Model | Style | Size | Steps | Guidance | Seed |
|---|---|---|---|---|---|
| Z-Image-Turbo (Apache-2.0) | photoreal | 768 x 1344 | 9 | 0.0 | 294532212 |

Every image you make stores these settings inside the PNG, so any result can be recreated or shared.

---

## Why this repo

| | Open Image Studio | Hosted image apps |
|---|---|---|
| Cost | Free after setup | Subscription or per-image |
| Privacy | Prompts and images never leave your machine | Sent to a server |
| Reproducible | Every PNG stores its prompt, seed and settings | Rarely |
| Models | Swap between 7 open models, add your own in one YAML block | Fixed |

## Which model should I use?

| Your hardware | Start with | Why |
|---|---|---|
| NVIDIA 16 GB+ (4080, 4090, 3090, A-series) | `z-image-turbo` | Best quality for its speed, photoreal, good text |
| NVIDIA 12-16 GB (3060 12GB, 4070) | `flux2-klein-4b` | ~13 GB, 4 steps, very fast |
| NVIDIA 8 GB | `sdxl` (or the above with offload) | Fits fully; huge ecosystem |
| NVIDIA 4-6 GB | `sd15`, or `sdxl` with `sequential_offload` | Works, slower |
| Apple Silicon 16 GB+ | `sdxl`, `flux2-klein-4b` | MPS backend, unified memory |
| Posters, signs, infographics | `qwen-image` | Best text rendering (needs 24 GB+ or offload) |
| CPU only | `sd15` | Works, but expect minutes per image |

`python scripts/doctor.py` tells you which models fit on your GPU. Bigger models still run on
smaller GPUs through CPU offload, just slower. Details and licenses: **[docs/MODELS.md](docs/MODELS.md)**.

## Features

- **Web UI** (Gradio): model picker with license and VRAM info, 11 style presets, 8 aspect ratios,
  seed control, batches, memory modes. Run `python app.py --listen` to use it from your phone on the same Wi-Fi.
- **CLI**: `python generate.py "prompt" -m sdxl -s cinematic -n 4`, or batch a whole `--prompts-file`.
- **Notebook**: `notebooks/quickstart.ipynb` for local Jupyter, with seed grids and side-by-side model comparison.
- **Automatic memory handling**: picks CUDA, Apple MPS or CPU, and full-GPU, model-offload or sequential-offload
  based on your VRAM. VAE tiling and slicing are on by default.
- **Reproducibility**: settings are embedded in each PNG (`read_png_settings()`) and logged to `outputs/history.jsonl`.
- **Conda-only environment** (conda-forge), plus a Dockerfile for GPU servers.

## Getting the best images

1. Describe **subject, setting, lighting, camera or medium, mood**, in that order.
2. Pick a **style preset** rather than piling on "masterpiece, 8k" tags.
3. Generate **4 images**, keep the best **seed**, then change one thing at a time.
4. For text in images, put the exact words in quotes and use `qwen-image` or `z-image-turbo`.

More: **[docs/PROMPTING.md](docs/PROMPTING.md)**

## Project layout

```
app.py                  web UI
generate.py             command line
studio/engine.py        loading, memory management, generation, metadata
configs/models.yaml     model registry (add models here)
configs/styles.yaml     style presets (add styles here)
scripts/doctor.py       environment and hardware check
notebooks/quickstart.ipynb
docs/                   install, models and licenses, prompting, troubleshooting, publishing
Dockerfile              GPU container
```

## Add your own model

Any `diffusers`-compatible text-to-image repo on Hugging Face works. Append to `configs/models.yaml`:

```yaml
  my-model:
    name: "My favourite fine-tune"
    repo: someone/some-sdxl-finetune
    pipeline_class: StableDiffusionXLPipeline
    license: check-the-model-card
    commercial_use: false
    gated: false
    vram_gb: 8
    steps: 30
    guidance: 6.0
    guidance_param: guidance_scale
    supports_negative: true
    base_resolution: 1024
    dtype: float16
```

## Licenses and responsible use

- The **code** in this repository is MIT licensed (see `LICENSE`).
- **Model weights have their own licenses.** Most models listed here allow commercial use
  (Apache-2.0 or OpenRAIL). `flux1-dev` is **non-commercial**. Always read the model card.
- Do not use this to create deceptive images of real people, non-consensual imagery, or anything
  illegal. Each model's acceptable-use terms apply.

## Credits

Built on [Hugging Face diffusers](https://github.com/huggingface/diffusers) and [Gradio](https://gradio.app),
with models from Tongyi-MAI, Black Forest Labs, Qwen and Stability AI.

Maintained by **Kalyani Dhusia** ([@kalyanidhusia](https://github.com/kalyanidhusia)). Issues and PRs welcome.
See [CONTRIBUTING.md](CONTRIBUTING.md).
