# Publishing this folder as a public GitHub repo

These steps take this folder from your computer to `github.com/<you>/open-image-studio`, where anyone can
clone it. Allow about 10 minutes.

## 0. One-time setup

```bash
conda install -n base -c conda-forge git gh     # skip if you already have git and gh
git config --global user.name  "Kalyani Dhusia"
git config --global user.email "you@example.com"   # use the email on your GitHub account
gh auth login                                       # choose GitHub.com > HTTPS > login with browser
```

## 1. Unzip and test locally first

```bash
unzip open-image-studio.zip
cd open-image-studio
conda env create -f environment.yml
conda activate open-image-studio
python scripts/doctor.py
python generate.py "a test image of a paper boat on a pond" -n 1
```

Do not publish until one image generates successfully on your machine.

## 2. Make sure nothing private gets committed

`.gitignore` already excludes `outputs/`, model caches, `.env` and notebook checkpoints. Check:

```bash
git init -b main
git status          # outputs/*.png, *.safetensors or tokens must NOT be listed
```

## 3a. Create and push with the GitHub CLI (fastest)

```bash
git add .
git commit -m "Initial release: Open Image Studio v0.1.0"
gh repo create open-image-studio --public --source=. --remote=origin --push \
  --description "Free, private, local ChatGPT-style image generation with open-weight models (Z-Image, FLUX.2, Qwen-Image, SDXL)"
```

## 3b. Or use the GitHub website

1. Go to https://github.com/new
2. Repository name: `open-image-studio`, set it to **Public**, and **do not** add a README, license or
   .gitignore (this folder already has them).
3. Click **Create repository**, then run:

```bash
git add .
git commit -m "Initial release: Open Image Studio v0.1.0"
git remote add origin https://github.com/kalyanidhusia/open-image-studio.git
git push -u origin main
```

## 4. Make it easy to find and use

```bash
gh repo edit --add-topic image-generation,stable-diffusion,flux,diffusers,gradio,text-to-image,local-ai,open-source,conda
gh repo edit --enable-discussions --enable-issues
gh release create v0.1.0 --title "v0.1.0" --notes "First public release. See README for setup."
```

On the repo page:
- **Settings > General > Social preview**: upload one of your best generated images.
- The fox example is already in `docs/assets/` and the README. To add more, save them as JPG
  (under about 500 KB) in `docs/assets/`, and use images from commercially licensed models.
- Pin the repo on your GitHub profile.

## 5. Check it works for a stranger

On another machine or in a fresh folder:

```bash
git clone https://github.com/kalyanidhusia/open-image-studio.git
cd open-image-studio && conda env create -f environment.yml
```

The GitHub Actions badge under the **Actions** tab should be green. That workflow checks the Python
syntax, the YAML configs and the notebook on every push.

## 6. Releasing v0.2.0 (Motion module)

From your local repo folder, with the new files copied in:

```bash
git checkout -b v0.2.0                 # optional: review on a branch first
git status                             # motion/output, motion/build, motion/voices must NOT be listed
git add -A
git commit -m "v0.2.0: Motion module - narrated EN/HI explainer videos from R (PCA episode)"
git checkout main && git merge v0.2.0  # if you used a branch
git push
git tag v0.2.0 && git push origin v0.2.0
gh release create v0.2.0 --title "v0.2.0 - Motion" --notes-file CHANGELOG.md
```

Publishing the release triggers **Actions → motion-render**. It renders the PCA episode on GitHub's
free runners and attaches `pca_en.mp4`, `pca_hi.mp4`, the SRTs and the covers to the release, so
people can watch them without installing anything. You can also run it by hand from the Actions tab
(**Run workflow**).

## 7. Later updates

```bash
git add -A
git commit -m "Describe the change"
git push
```

For a new version: bump `__version__` in `studio/__init__.py`, then
`gh release create v0.2.0 --generate-notes`.
