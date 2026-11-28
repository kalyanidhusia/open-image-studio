# Troubleshooting

**`CUDA out of memory`**
Set *Memory mode* to `model_offload` (then `sequential_offload`), use a smaller aspect ratio, set
*Images* to 1, or switch to `flux2-klein-4b` or `sdxl`. Close other GPU apps (games, browsers with
hardware acceleration).

**It runs on CPU even though I have an NVIDIA GPU**
`python scripts/doctor.py` will say so. Install the CUDA build of PyTorch (INSTALL.md, step 3) and
update your NVIDIA driver.

**`has no ZImagePipeline` / `Flux2KleinPipeline` / `QwenImagePipeline`**
Your diffusers is older than the model. Run `conda update -c conda-forge diffusers`. If that is not
enough, run `pip install --no-deps -U diffusers`.

**`401` / `403` / `gated repo`**
Accept the model's terms on Hugging Face, then run `hf auth login`. Only `flux1-dev` needs this.

**Black or blank images**
This is usually fp16 overflow on older GPUs. Edit the model's `dtype` in `configs/models.yaml` to
`bfloat16` if your GPU supports it (RTX 30-series or newer); on Apple Silicon, update macOS and PyTorch.

**Download is very slow or stalls**
Downloads resume when you run again. `hf-xet` (installed by default) speeds them up. You can also
pre-download: `hf download Tongyi-MAI/Z-Image-Turbo`.

**Disk filling up**
Run `hf cache scan` to see the size of each model, and `hf cache delete` to remove the ones you
don't use.

**Apple Silicon is slow**
That is expected: an M-series Mac is roughly 3-10x slower than a modern NVIDIA card. Use `sdxl` or
`flux2-klein-4b`, and close memory-heavy apps.

**Gradio link not opening from my phone**
Use `python app.py --listen` and open `http://<computer-ip>:7860` on the same Wi-Fi. Your firewall may
ask you to allow Python.
