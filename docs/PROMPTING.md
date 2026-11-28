# Prompting for the best images

## The recipe

**Subject + details, setting, lighting, camera or medium, mood or color**

> An elderly fisherman mending a bright orange net, on a weathered wooden dock in a Norwegian fjord,
> low golden-hour sun from the left, shot on a 50mm lens at f/2, calm and nostalgic, muted blues with warm highlights

The newer models (Z-Image, FLUX.2, Qwen-Image) understand **full sentences** much better than tag lists.
Write the way you would brief a photographer or illustrator.

## Workflow that works

1. **Explore.** Set *Images = 4* with a random seed.
2. **Lock.** Copy the seed of the best result into *Seed*.
3. **Refine.** Change one thing per run: a word, the style, the aspect ratio.
4. **Finalize.** Raise steps a little (SDXL 30 to 40; turbo models gain little beyond their default).

## Text inside images

- Put the exact text in quotes: `a cafe chalkboard that says "FRESH BAGELS - $3"`
- Keep it short. One to six words is reliable; long paragraphs still fail sometimes.
- Best models for text: `qwen-image`, then `z-image-turbo`, then `flux2-klein-4b`.

## Guidance (CFG)

- Turbo and distilled models (`z-image-turbo`, `flux1-schnell`) are tuned for **0**. Leave it there.
- `flux2-klein-4b`: about 1.0. `flux1-dev`: 3-4.
- `sdxl`: 5-7. `sd15`: 7-8. Higher values follow the prompt more literally but look harsher.

## Negative prompts

Only SDXL, SD1.5 and Qwen-Image use them (the box hides itself for other models). Keep them short:
`blurry, lowres, watermark, extra fingers`.

## Aspect ratio matters

Pick the frame before you write: **9:16** for phone wallpapers and stories, **16:9** for slides and
banners, **2:3** for portraits and posters, **1:1** for icons and avatars.

## Style presets

The presets in `configs/styles.yaml` wrap your prompt with proven style language. Start from
`photoreal`, `cinematic`, `illustration` or `scientific-figure`, and edit the YAML to make your own.

## Common fixes

| Problem | Try |
|---|---|
| Looks plastic or AI-like | `photoreal` style; add "natural skin texture, film grain"; lower CFG |
| Ignores part of the prompt | Move the important part first; shorten; use a stronger model |
| Weird hands or faces | Generate 4 and pick one; describe the pose simply; use the `portrait` style |
| Washed out or oversaturated | Adjust CFG; name a specific lighting setup |
| Same composition every time | Change the seed; describe the camera angle explicitly |
