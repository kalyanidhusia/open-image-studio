# Open Image Studio

**Free, private, local studio for images and animated science explainers.** No subscription,
no API keys, no uploads. Version 0.2.0 has two modules:

| Module | What it makes | Start here |
|---|---|---|
| **Images** | ChatGPT-style images from open-weight models (Z-Image-Turbo, FLUX.2 [klein], Qwen-Image, FLUX.1, SDXL) in a web UI, CLI or notebook | below |
| **Motion** *(new)* | Narrated 1080×1920 data-science explainer videos from R plots (gganimate), in English and Hindi, with captions | [motion/README.md](motion/README.md) |

Each module has its own conda environment and can be used on its own.

### What's new in v0.2.0
- **Motion module:** turns R plots into narrated, captioned **1080×1920 Reels and Shorts** in **English and Hindi**
  (two separate full versions, no mixing), at no cost.
- **Narration-first timing:** each scene's animation is rendered to exactly the length of its narration.
- **Fixed layout zones:** every title, label and caption stays inside its own box (wrap, then shrink, then
  shorten with a warning), leaving space for the app's own buttons. Preview the zones with `--show-boxes`.
- **Voices:** free Piper TTS by default, any command-line TTS (e.g. your own cloned voice), or silent drafts.
- **First episode, "PCA in one minute":** five scenes, from an expression table to separated cell types.
- **Free cloud rendering:** publishing a GitHub Release renders the episodes and attaches the videos.
- Images module: README example with an exact reproduction command.

Full list: [CHANGELOG.md](CHANGELOG.md).

## Images: quick start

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

## Motion: quick start

```bash
conda env create -f motion/environment.yml
conda activate ois-motion
python motion/doctor.py                                           # FFmpeg, R packages, fonts, voices

python motion/make_episode.py pca --lang en --voice silent        # 1. quick silent draft
open motion/output/pca_en.mp4                                     #    (macOS; use your video player elsewhere)
python motion/make_episode.py pca                                 # 2. final: narrated EN + HI
```

| Want to… | Command |
|---|---|
| See the layout zones drawn on the video | `python motion/make_episode.py pca --lang en --voice silent --show-boxes` |
| Rebuild one scene only | `python motion/make_episode.py pca --scenes s03_spin --voice silent` |
| Open with an image from the Images module | `python motion/make_episode.py pca --cover outputs/<date>/<image>.png` |
| Narrate with your own voice | `python motion/make_episode.py pca --voice command` (set it in `motion/config.local.yaml`) |
| Start a new episode | `python motion/new_episode.py kmeans` |

Each build writes `<id>_<lang>.mp4`, `.srt` captions, a `_cover.jpg` thumbnail and an `.episode.json`
manifest to `motion/output/`. Unchanged scenes are cached, so rebuilding after a text edit is quick.

Each episode is defined by one YAML file (narration and on-screen text, EN and HI) and a few short
`gganimate` scenes. The tool writes the narration (free Piper TTS, or your own voice), renders every
plot to exactly the length of its narration, adds captions and branding, and exports a ready-to-post
Reel plus SRT captions and a thumbnail. Details: **[motion/README.md](motion/README.md)**.

**Layout.** The phone frame is split into fixed zones, all set in `motion/brand.yaml`:

```
┌──────────────────────────┐   y=0
│ brand  (name + tagline)   │   110-250
│ header (title + subtitle) │   270-560
│                           │
│ plot   (state label,      │   580-1290
│         legend, axes)     │
│                           │
│ caption (narration)       │   1310-1530
│ ░░ app buttons / text ░░  │   1530-1920 left empty
└──────────────────────────┘   y=1920   (x > 950 also kept clear)
```

---

## Why this repo

| | Open Image Studio | Hosted image apps |
|---|---|---|
| Cost | Free after setup | Subscription or per-image |
| Privacy | Prompts and images never leave your machine | Sent to a server |
| Reproducible | Every PNG stores its prompt, seed and settings | Rarely |
| Models | Swap between 7 open models, add your own in one YAML block | Fixed |
| Video explainers | Narrated EN + HI Reels from your own R code, $0 | Paid video tools or editing by hand |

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

## Motion features

- **R-native scenes:** each scene is a short `build_scene(txt, ctx)` function returning a gganimate object.
  Size, fonts, theme, layout and length are handled for you.
- **English and Hindi:** two full versions per episode. Devanagari is shaped and measured correctly with `ragg`.
- **Captions with exact timing,** burned in and as `.srt`, generated from the narration itself (no speech recognition).
- **Branding in one file:** `motion/brand.yaml` sets the colours, fonts, tagline (per language) and layout
  zones. It ships with the Koshish look.
- **Loudness normalised** to -14 LUFS, H.264/AAC, 30 fps, fast-start MP4: ready to upload.
- **Standalone:** copy the `motion/` folder anywhere and it still works.
- **R scene playground:** `motion/notebooks/scene_playground.ipynb` previews one scene in seconds.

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

motion/                 animated explainer videos (standalone module, own env)
  make_episode.py         build an episode -> MP4 + SRT + thumbnail + manifest
  new_episode.py          start a new episode from the template
  doctor.py               check FFmpeg, R packages, fonts, voices
  brand.yaml              colours, fonts, tagline, layout zones (Koshish look)
  motionkit/              Python orchestrator (voice, timing, captions, FFmpeg)
  R/                      theme, scene renderer, caption/brand cards (ragg + gganimate + av)
  episodes/pca/           "PCA in one minute": episode.yaml + 5 scenes
  episodes/_template/     starting point for new episodes
  notebooks/              R scene playground

.github/workflows/
  ci.yml                  syntax, config, notebook and episode checks; R parse check
  motion-render.yml       renders episodes on release and attaches the videos
CHANGELOG.md            what changed in each version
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
- **Piper TTS** (`piper-tts`) is GPL-3.0. The Motion module only calls it as a separate program, so this
  repository stays MIT. Each Piper **voice** has its own license (see its model card).
- Do not use this to create deceptive images of real people, non-consensual imagery, or anything
  illegal. Each model's acceptable-use terms apply.

## Credits

Images: [Hugging Face diffusers](https://github.com/huggingface/diffusers) and [Gradio](https://gradio.app),
with models from Tongyi-MAI, Black Forest Labs, Qwen and Stability AI.
Motion: [ggplot2](https://ggplot2.tidyverse.org), [gganimate](https://gganimate.com), [av](https://docs.ropensci.org/av/),
[ragg](https://ragg.r-lib.org), [Piper](https://github.com/OHF-Voice/piper1-gpl) and [FFmpeg](https://ffmpeg.org).

Maintained by **Kalyani Dhusia** ([@kalyanidhusia](https://github.com/kalyanidhusia)). Issues and PRs welcome.
See [CONTRIBUTING.md](CONTRIBUTING.md).
