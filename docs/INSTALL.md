# Installing Open Image Studio locally

Expect about 15 minutes, plus model download time (each model is 5-40 GB and downloads once on first use).

## 0. What you need

| | Minimum | Recommended |
|---|---|---|
| GPU | NVIDIA 6 GB, or Apple Silicon (M1+) | NVIDIA 12-24 GB |
| RAM | 16 GB | 32 GB+ (CPU offload uses system RAM) |
| Disk | 30 GB free | 100 GB+ on an SSD |
| OS | Windows 10/11, macOS 13+, Linux | |

NVIDIA users need an up-to-date driver. Check with `nvidia-smi`; it should report CUDA 12.x or newer.

## 1. Install conda (Miniforge)

If you already have conda or mamba, skip this step.

- **Windows**: download *Miniforge3-Windows-x86_64.exe* from https://conda-forge.org/download/, install it,
  then open **Miniforge Prompt** from the Start menu.
- **macOS / Linux**:
  ```bash
  curl -L -O "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
  bash Miniforge3-$(uname)-$(uname -m).sh
  # restart the terminal
  ```

## 2. Get the code

```bash
git clone https://github.com/kalyanidhusia/open-image-studio.git
cd open-image-studio
```

Or download the ZIP from GitHub (**Code > Download ZIP**), unzip it, and `cd` into the folder.

## 3. Create the environment (conda-forge only)

```bash
conda env create -f environment.yml
conda activate open-image-studio
```

**NVIDIA GPU, but conda installed a CPU-only PyTorch?** This happens if the env was solved where the
driver was not visible. Force the CUDA build:

```bash
# Linux / macOS shells
CONDA_OVERRIDE_CUDA=12.6 conda install -n open-image-studio -c conda-forge "pytorch=*=cuda*"
# Windows (Miniforge Prompt)
set CONDA_OVERRIDE_CUDA=12.6
conda install -n open-image-studio -c conda-forge "pytorch=*=cuda*"
```

## 4. Check everything

```bash
python scripts/doctor.py
```

It reports your GPU and VRAM, whether PyTorch sees it, and which models fit fully on the GPU and which
will use offload. It also flags any model your `diffusers` version is too old for.

**If a model shows `[warn]`** (needs newer diffusers): first try `conda update -c conda-forge diffusers`.
If conda-forge has not caught up yet, this is the one place pip is justified, and it touches only diffusers:

```bash
pip install --no-deps -U diffusers
```

## 5. Where models are stored (optional but recommended)

Models are cached in `~/.cache/huggingface`. To keep them on a bigger drive:

```bash
# Linux / macOS (add to ~/.bashrc or ~/.zshrc)
export HF_HOME=/path/to/big/drive/hf-cache
# or set it only for this env:
conda env config vars set HF_HOME=/path/to/big/drive/hf-cache -n open-image-studio
conda activate open-image-studio
```

## 6. Run it

**Web UI**
```bash
python app.py              # opens http://127.0.0.1:7860
python app.py --listen     # also reachable at http://<your-ip>:7860 on your network
python app.py --share      # temporary public link (anyone with the link can use your GPU)
```
The first generation with a model downloads it. Watch the terminal for progress.

**Command line**
```bash
python generate.py --list
python generate.py "a cozy reading nook with rain on the window" -s cinematic -n 4
```

**Jupyter**
```bash
python -m ipykernel install --user --name open-image-studio --display-name "Open Image Studio"
jupyter lab notebooks/quickstart.ipynb
```

## 7. Gated models (only `flux1-dev`)

1. Create a free account at https://huggingface.co and open https://huggingface.co/black-forest-labs/FLUX.1-dev
2. Accept the license.
3. Create a *read* token at https://huggingface.co/settings/tokens
4. `hf auth login` and paste the token.

## 8. Docker (Linux GPU servers)

Requires the NVIDIA Container Toolkit.

```bash
docker build -t open-image-studio .
docker run --gpus all -p 7860:7860 -v $HOME/.cache/huggingface:/home/mambauser/.cache/huggingface \
  -v $PWD/outputs:/app/outputs open-image-studio
```

## 9. Updating

```bash
git pull
conda env update -n open-image-studio -f environment.yml --prune
```

## Uninstall

```bash
conda env remove -n open-image-studio
# and delete the model cache to free disk space:
hf cache delete     # interactive
```

Having problems? See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
