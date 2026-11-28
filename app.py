"""Open Image Studio - local web UI.

    conda activate open-image-studio
    python app.py                 # http://127.0.0.1:7860
    python app.py --listen        # reachable from other devices on your network
    python app.py --share         # temporary public gradio.live link
"""

from __future__ import annotations

import argparse

import gradio as gr

from studio.engine import (
    ASPECT_RATIOS,
    MEMORY_MODES,
    ImageEngine,
    default_model_key,
    detect_device,
    load_models,
    load_styles,
)

ENGINE = ImageEngine()
MODELS = load_models()
STYLES = load_styles()
HW = detect_device()


def model_card(key: str) -> str:
    m = MODELS[key]
    commercial = "yes" if m.get("commercial_use") else "**no - personal/research only**"
    gated = " | **gated: accept terms + `hf auth login`**" if m.get("gated") else ""
    fit = ""
    if HW["device"] == "cuda":
        fit = (
            " | fits fully on your GPU"
            if HW["vram_gb"] >= m["vram_gb"] + 1.5
            else " | will use CPU offload on your GPU (slower, still works)"
        )
    return (
        f"**{m['name']}**  \n`{m['repo']}` | {m.get('params', '?')} params | ~{m['vram_gb']} GB VRAM{fit}  \n"
        f"License: {m['license']} | Commercial use: {commercial}{gated}  \n{m.get('notes', '')}"
    )


def on_model_change(key: str):
    m = MODELS[key]
    return (
        model_card(key),
        gr.update(value=m["steps"]),
        gr.update(value=m["guidance"]),
        gr.update(visible=bool(m.get("supports_negative"))),
    )


def run(prompt, negative, model_key, style, aspect, steps, guidance, seed, count, memory_mode,
        progress=gr.Progress(track_tqdm=True)):
    try:
        status = ENGINE.load(model_key, memory_mode)
        results = ENGINE.generate(
            prompt=prompt,
            model_key=model_key,
            negative_prompt=negative or "",
            style=style,
            aspect=aspect,
            steps=int(steps),
            guidance=float(guidance),
            seed=int(seed),
            count=int(count),
            memory_mode=memory_mode,
        )
    except Exception as exc:
        raise gr.Error(str(exc))
    gallery = [(r.path, f"seed {r.seed} | {r.seconds}s") for r in results]
    last = results[-1].settings
    info = (
        f"{status}  \n{len(results)} image(s) | {last['width']}x{last['height']} | {last['steps']} steps | "
        f"guidance {last['guidance']} | seeds {results[0].seed}-{results[-1].seed}  \nSaved to `outputs/`"
    )
    return gallery, info, results[0].seed


def build_ui() -> gr.Blocks:
    default = default_model_key()
    hw_line = f"{HW['name']}" + (f" ({HW['vram_gb']} GB)" if HW["vram_gb"] else "")

    with gr.Blocks(title="Open Image Studio") as demo:
        gr.Markdown(
            "# Open Image Studio\nFree, private, local image generation with open-weight models.  \n"
            f"Hardware detected: **{hw_line}**"
        )
        with gr.Row():
            with gr.Column(scale=5):
                prompt = gr.Textbox(
                    label="Prompt",
                    lines=4,
                    placeholder="A red fox reading a newspaper in a sunlit Paris cafe, morning light",
                )
                negative = gr.Textbox(
                    label="Negative prompt (things to avoid)",
                    lines=2,
                    visible=bool(MODELS[default].get("supports_negative")),
                )
                with gr.Row():
                    model = gr.Dropdown(
                        choices=[(m["name"], k) for k, m in MODELS.items()], value=default, label="Model"
                    )
                    style = gr.Dropdown(choices=list(STYLES), value="none", label="Style preset")
                    aspect = gr.Dropdown(choices=list(ASPECT_RATIOS), value="1:1 square", label="Aspect ratio")
                card = gr.Markdown(model_card(default))
                with gr.Accordion("Advanced", open=False):
                    with gr.Row():
                        steps = gr.Slider(1, 80, value=MODELS[default]["steps"], step=1, label="Steps")
                        guidance = gr.Slider(0.0, 15.0, value=MODELS[default]["guidance"], step=0.1,
                                             label="Guidance / CFG")
                    with gr.Row():
                        seed = gr.Number(value=-1, precision=0, label="Seed (-1 = random)")
                        count = gr.Slider(1, 8, value=1, step=1, label="Images")
                        memory = gr.Dropdown(choices=MEMORY_MODES, value="auto", label="Memory mode")
                go = gr.Button("Generate", variant="primary", size="lg")
            with gr.Column(scale=6):
                gallery = gr.Gallery(label="Results", columns=2, height=640, show_label=False)
                info = gr.Markdown()
                last_seed = gr.Number(label="Seed of first image (reuse it to iterate)", interactive=False)

        model.change(on_model_change, model, [card, steps, guidance, negative])
        inputs = [prompt, negative, model, style, aspect, steps, guidance, seed, count, memory]
        go.click(run, inputs, [gallery, info, last_seed])
        prompt.submit(run, inputs, [gallery, info, last_seed])

        gr.Markdown(
            "Tips: lock a seed and change one word at a time; use *Images = 4* to explore; "
            "see `docs/PROMPTING.md`. Check each model's license before commercial use."
        )
    return demo


def main() -> None:
    ap = argparse.ArgumentParser(description="Open Image Studio web UI")
    ap.add_argument("--listen", action="store_true", help="bind 0.0.0.0 (LAN access)")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--share", action="store_true", help="create a temporary public link")
    ap.add_argument("--preload", action="store_true", help="load the default model at startup")
    args = ap.parse_args()
    if args.preload:
        print(ENGINE.load(default_model_key()))
    build_ui().queue(max_size=16).launch(
        server_name="0.0.0.0" if args.listen else "127.0.0.1",
        server_port=args.port,
        share=args.share,
        inbrowser=not args.listen,
    )


if __name__ == "__main__":
    main()
