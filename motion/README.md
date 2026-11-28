# Motion: animated data-science explainers

Turn a short script and a few R plots into a **ready-to-post 1080 × 1920 Reel or Short**, with
narration, captions, branding and an English and a Hindi version. Everything runs locally and costs **$0**.

```bash
conda env create -f motion/environment.yml
conda activate ois-motion
python motion/doctor.py
python motion/make_episode.py pca --lang en --voice silent   # quick silent draft first
python motion/make_episode.py pca          # -> motion/output/pca_en.mp4 and pca_hi.mp4
```

It is part of [Open Image Studio](../README.md), but the `motion/` folder is **standalone**:
copy it anywhere and it still works. It needs no files from the rest of the repo.

## How an episode is made

```
episode.yaml (narration + on-screen text, EN and HI)
      │
      ├─ 1. voice:     each sentence → WAV (Piper, your own voice, or silent)
      ├─ 2. timing:    exact start/end of every sentence → scene length
      ├─ 3. animation: R + gganimate renders each scene to exactly that length (ragg + av)
      ├─ 4. cards:     captions, brand bar, title rendered by R (correct Devanagari shaping)
      └─ 5. assembly:  FFmpeg joins scenes, overlays cards, normalises loudness (-14 LUFS)
             → <id>_<lang>.mp4 · .srt · _cover.jpg · .episode.json
```

The narration is generated first, so the plots are rendered to match the voice. You never sync
anything by hand. Captions come with exact timings for free, because we know where every
sentence starts.

## Commands

| Task | Command |
|---|---|
| List episodes | `python motion/make_episode.py --list` |
| Full episode, both languages | `python motion/make_episode.py pca` |
| One language | `python motion/make_episode.py pca --lang hi` |
| Fast draft (no audio) | `python motion/make_episode.py pca --voice silent` |
| Preview one scene | `python motion/make_episode.py pca --scenes s03_spin --voice silent` |
| Intro image (e.g. made with the image studio) | `python motion/make_episode.py pca --cover outputs/2026-11-28/x.png` |
| Your own voice | `python motion/make_episode.py pca --voice command` (see below) |
| New episode from template | `python motion/new_episode.py kmeans` |
| Tweak a scene interactively | `jupyter lab motion/notebooks/scene_playground.ipynb` (R kernel) |

Unchanged scenes are cached, so re-running after a text edit is quick. Use `--force` to rebuild everything.

## Outputs (`motion/output/`)

| File | Use |
|---|---|
| `pca_en.mp4` | Upload to Reels, Shorts, TikTok or LinkedIn (H.264 + AAC, 30 fps, faststart) |
| `pca_en.srt` | Upload as closed captions (YouTube accepts SRT) |
| `pca_en_cover.jpg` | Thumbnail or cover frame |
| `pca_en.episode.json` | Manifest: scenes, sentence timings, captions. Other tools (e.g. an avatar pipeline) can consume it. |

## Voices

| Backend | What | Setup |
|---|---|---|
| `piper` (default) | Free local neural TTS; English `en_US-lessac-medium`, Hindi `hi_IN-priyamvada-medium` | Voices download automatically on first use |
| `command` | Any TTS you can call from a terminal, e.g. **your own cloned voice** | Set `voice.command.template` in `config.local.yaml` |
| `silent` | No audio; timing estimated from text | Nothing |

```bash
cp motion/config.example.yaml motion/config.local.yaml   # git-ignored; edit voices here
```

Piper voices are trained on different datasets with their own licenses. Check a voice's `MODEL_CARD`
before commercial use. Piper itself (`piper-tts`) is GPL-3.0. This project only **calls** it as a
separate program, so the code here stays MIT.

## Make your own episode

1. `python motion/new_episode.py kmeans`
2. Edit `motion/episodes/kmeans/episode.yaml`. List narration one sentence per item, and put the
   on-screen strings under `text:`.
3. Edit or add `scenes/*.R`. Each file defines `build_scene(txt, ctx)` and returns a gganimate object:

```r
build_scene <- function(txt, ctx) {
  ggplot(df, aes(x, y, colour = group)) +
    geom_point(size = 4) +
    scale_colour_manual(values = ctx$palette) +
    labs(title = wrap_txt(txt$title, 20)) +
    transition_states(step, wrap = FALSE) +
    ease_aes("cubic-in-out")
}
```

You don't set the size, fonts, theme or length. The renderer does that, and keeps everything inside
the phone-safe area.

4. `python motion/make_episode.py kmeans --voice silent` to draft, then without `--voice` for the real thing.

## Layout: every word has a box

The 1080×1920 frame is split into fixed zones, defined in `brand.yaml` → `layout`:

| Zone | Pixels [left, top, right, bottom] | Holds |
|---|---|---|
| brand | 70, 110, 950, 250 | name + tagline |
| header | 70, 270, 950, 560 | scene title (≤2 lines) + subtitle (≤2 lines), from `episode.yaml` |
| plot | 50, 580, 950, 1290 | the ggplot: short state label, legend, axes, panel |
| caption | 70, 1310, 950, 1530 | narration caption (≤2 lines) |
| *(empty)* | below 1530, right of 950 | left free for the app's buttons, username and description |

Every string is measured on the real renderer (so Devanagari is measured correctly). It **wraps** to
its box, then **shrinks** within limits, and only as a last resort is **shortened with "…"**. The build
prints a warning naming the text to shorten. To see the zones drawn on the video:

```bash
python motion/make_episode.py pca --lang en --voice silent --show-boxes   # -> pca_en_boxes.mp4
```

Rules for scene authors: don't set `title`/`subtitle` in R (they come from `episode.yaml`). Use
`labs(title = "{closest_state}")` only for a short state label. Keep any in-panel `geom_text` inside the
axis limits, using the `clamp()` helper.

## Caption style

Captions sit in a rounded box with a cyan outline. To change it, edit `draw_caption()` in
`motion/R/render_cards.R`, or run one of these (macOS `sed`; on Linux drop the `''`):

```bash
sed -i '' 's/col = alpha(col\$accent1, 0.55), lwd = 1.2/col = NA/' motion/R/render_cards.R   # no outline
sed -i '' 's/fill = alpha(col\$caption_bg, 0.86)/fill = NA/' motion/R/render_cards.R         # no fill (text only)
```

Text cards are re-rendered on every build, so the change shows up on the next run without re-rendering the animations.

## Branding

`motion/brand.yaml` holds the name, the tagline (per language), the colours, the font preferences and
the Reels safe zones. It ships with the **Koshish** look. Change that one file to rebrand everything.

## Hindi text

R renders all text with `ragg`, which shapes Devanagari correctly (conjuncts, matras). You need
one Devanagari font installed. macOS has Kohinoor Devanagari and Windows has Nirmala UI.
On Linux: `sudo apt install fonts-noto-core`. `python motion/doctor.py` shows which font it found.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Something fails | `python motion/doctor.py` checks FFmpeg, every R package, fonts and voices |
| `WARNING text too long for its box` | Shorten that line in `episode.yaml`. It was cut with "…" to stay inside its zone. |
| Hindi shows boxes or broken letters | Install a Devanagari font (see *Hindi text*), then rebuild |
| `piper-tts is not installed` | `pip install piper-tts` inside `ois-motion`, or draft with `--voice silent` |
| A scene looks wrong | Rebuild just that scene: `--scenes <id> --voice silent`, or open it in the R playground notebook |
| Browser tabs open during rendering | You have a pre-release copy. Update to v0.2.0 (`R/render_scene.R` should contain `video <- animate(`). |
| Want a clean rebuild | Add `--force` |

## Episodes

| Episode | Scenes | Languages |
|---|---|---|
| `pca`: PCA in one minute | expression table → two random genes → spin a line → rotate → groups appear | EN, HI |

Planned: k-means, regression and residuals, multiple testing and volcano plots, batch effects, and
zero-inflated counts (Python phase, with [BoilPlot](https://github.com/laraj1/boilplot-pyhton)).
