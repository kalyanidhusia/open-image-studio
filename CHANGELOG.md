# Changelog

## v0.2.0 (2026-11-28)

### New: Motion module (`motion/`)
- Narrated **1080×1920 explainer videos** from R plots (ggplot2 + gganimate + av), ready for Reels, Shorts and TikTok.
- **English and Hindi** as two separate full versions per episode; Devanagari is shaped correctly through `ragg`.
- **Narration-first timing**: each scene's animation is rendered to exactly the length of its narration,
  so nothing is synced by hand.
- **Voices**: Piper TTS (free, local; default), any command-line TTS such as your own cloned voice,
  or silent drafts.
- **Captions** burned in, with exact timings, plus a `.srt` file; **brand bar**, optional **cover intro**
  from an image made by the Images module; loudness normalised to -14 LUFS.
- Outputs an `.episode.json` **manifest** (scenes, sentence timings, captions) for downstream tools.
- First episode: **PCA in one minute** (5 scenes, EN + HI). Plus an episode template, `new_episode.py`,
  `doctor.py`, and an R scene-playground notebook.
- Standalone: the `motion/` folder works when copied anywhere, with its own conda env (`ois-motion`).
- GitHub Actions workflow renders episodes on CPU and attaches the videos to GitHub Releases.

- **Layout zones** (brand, header, plot, caption, plus empty app-UI area) in `brand.yaml`. All text is
  measured, wrapped, shrunk and only then shortened to stay inside its box; the build warns about
  shortened text. `--show-boxes` previews the zones.
- Fixes from the first real render: overlapping titles and subtitles, white side bars on fixed-aspect plots,
  cluster labels covering points, stray grid lines in the heatmap, Safari opening on each scene.

### Images
- README example image (fox in a Paris café) with an exact reproduction command.

## v0.1.0 (2026-11-27)
- First release: local image generation web UI, CLI and notebook; 7 open-weight models; style presets;
  automatic memory modes; PNG metadata; conda env; Dockerfile.
