# Models and licenses

All of these are open-weight and run locally. Check the linked model card before any commercial use,
because licenses attach to individual checkpoints rather than to model families.

| Key | Model | Params | VRAM (full GPU) | Steps | License | Commercial |
|---|---|---|---|---|---|---|
| `z-image-turbo` | [Tongyi-MAI/Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) | 6B | ~16 GB | 9 | Apache-2.0 | Yes |
| `flux2-klein-4b` | [black-forest-labs/FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) | 4B | ~13 GB | 4 | Apache-2.0 | Yes |
| `qwen-image` | [Qwen/Qwen-Image](https://huggingface.co/Qwen/Qwen-Image) | 20B | ~42 GB | 30-50 | Apache-2.0 | Yes |
| `flux1-schnell` | [black-forest-labs/FLUX.1-schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell) | 12B | ~24 GB | 4 | Apache-2.0 | Yes |
| `sdxl` | [stabilityai/stable-diffusion-xl-base-1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) | 3.5B | ~8 GB | 30 | CreativeML OpenRAIL++-M | Yes, with use restrictions |
| `sd15` | [stable-diffusion-v1-5/stable-diffusion-v1-5](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5) | 0.9B | ~4 GB | 30 | CreativeML OpenRAIL-M | Yes, with use restrictions |
| `flux1-dev` | [black-forest-labs/FLUX.1-dev](https://huggingface.co/black-forest-labs/FLUX.1-dev) | 12B | ~24 GB | 28 | FLUX.1 [dev] Non-Commercial | **No** (gated) |

VRAM figures are approximate for keeping the whole model on the GPU in bf16/fp16. With
`model_offload`, most models run on 8-12 GB cards; with `sequential_offload`, on 4-6 GB (slowly).

## Memory modes

| Mode | What it does | Use when |
|---|---|---|
| `auto` | Picks one of the below from your VRAM | Default |
| `gpu` | Whole model on GPU | VRAM >= model size |
| `model_offload` | Moves each sub-model to the GPU only while it runs | VRAM is 50-90% of model size |
| `sequential_offload` | Streams layers to the GPU one at a time | Very low VRAM; 3-10x slower |
| `cpu` | No GPU | Last resort |

## Why these models

- **Z-Image-Turbo** is the default: a distilled 6B model with strong photorealism and English and Chinese
  text rendering in 8-9 steps, under Apache-2.0.
- **FLUX.2 [klein] 4B** is Black Forest Labs' smallest FLUX.2. It is very fast and fits about 13 GB.
- **Qwen-Image** is the pick for images full of text (posters, slides, signage). It is large.
- **FLUX.1 [schnell]** is older, but it has the largest LoRA ecosystem.
- **SDXL / SD1.5** are mature, run on modest hardware, and have thousands of community fine-tunes.

Larger and newer open-weight models exist (for example FLUX.2 [dev], HunyuanImage 3.0, Qwen-Image 2.x),
but they either need data-center GPUs or carry non-commercial or research-only licenses. You can add them
to `configs/models.yaml` if your hardware and use case allow.

## Not included on purpose

"Free ChatGPT image" bypass repositories, shared-account pools and cracked clients. They break often,
violate terms of service, and are a common malware vector.
