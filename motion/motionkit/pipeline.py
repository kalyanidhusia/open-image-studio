"""Episode build: narration -> scene timing -> R animation -> captions -> final MP4 + SRT + manifest.

Order matters: audio is generated first so each scene's animation is rendered to exactly
the length of its narration. Nothing needs manual syncing.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__
from .captions import Cue, cues_for_sentence, write_srt
from .config import BUILD_DIR, OUTPUT_DIR, R_DIR, load_brand, load_config, load_episode, pick, resolve
from .media import concat_wavs, duration, ffmpeg, h264_args, silence
from .rbridge import render_cards, render_scene
from .tts import Voice

COVER_SECONDS = 2.5


@dataclass
class BuildOptions:
    langs: list[str] | None = None
    voice: str | None = None          # override backend: piper | command | silent
    cover: str | None = None          # image for a 2.5 s intro (e.g. from the image studio)
    scenes: list[str] | None = None   # build only these scene ids (quick previews)
    captions: bool = True
    brand_bar: bool = True
    show_boxes: bool = False          # overlay the layout zones (design aid)
    force: bool = False               # ignore caches
    config: str | None = None
    brand: str | None = None


@dataclass
class SceneResult:
    id: str
    start: float
    end: float
    segment: Path
    audio: Path
    sentences: list[dict] = field(default_factory=list)


def _hash(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        h.update(p if isinstance(p, bytes) else json.dumps(p, sort_keys=True, ensure_ascii=False).encode())
    return h.hexdigest()[:16]


def _r_sources(ep_dir: Path) -> bytes:
    files = sorted(list(ep_dir.rglob("*.R")) + list(R_DIR.glob("*.R")))
    return b"".join(f.read_bytes() for f in files)


def _hex(color: str) -> str:
    return "0x" + color.lstrip("#")


def _log(msg: str) -> None:
    print(msg, flush=True)


def _report_fit(path: Path) -> None:
    """Tell the author which strings had to shrink or were cut to fit their zone."""
    if not path.exists():
        return
    try:
        items = json.loads(path.read_text(encoding="utf-8") or "[]")
    except json.JSONDecodeError:
        return
    cut = [i for i in items if i.get("status") == "truncated"]
    shrunk = [i for i in items if i.get("status") == "shrunk"]
    if shrunk:
        _log(f"      note: {len(shrunk)} text(s) set smaller to fit their box")
    for i in cut:
        _log(f"  WARNING text too long for its box ({i.get('where')}), shortened with '...':\n"
             f"           \"{i.get('text')}\"  -> shorten it in episode.yaml")


def build_episode(name: str, opts: BuildOptions | None = None) -> list[Path]:
    opts = opts or BuildOptions()
    ep, ep_dir = load_episode(name)
    cfg = load_config(opts.config)
    brand = load_brand(opts.brand)
    langs = opts.langs or ep.get("languages", ["en"])
    outputs = []
    for lang in langs:
        outputs.append(_build_lang(ep, ep_dir, lang, cfg, brand, opts))
    return outputs


def _build_lang(ep: dict, ep_dir: Path, lang: str, cfg: dict, brand: dict, opts: BuildOptions) -> Path:
    t0 = time.time()
    vid = brand["video"]
    W, H, FPS = vid["width"], vid["height"], vid["fps"]
    tm = cfg["timing"]
    voice = Voice(cfg, opts.voice)
    work = BUILD_DIR / ep["id"] / lang
    work.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    title = pick(ep["title"], lang)
    _log(f"\n== {ep['id']} [{lang}] '{title}' | voice: {voice.describe(lang)} ==")

    scenes = [s for s in ep["scenes"] if not opts.scenes or s["id"] in opts.scenes]
    if not scenes:
        raise SystemExit(f"No scenes match {opts.scenes}")

    cover = opts.cover or ep.get("cover")
    cover_path = None
    if cover:
        cp = Path(cover)
        cover_path = cp if cp.is_absolute() else (ep_dir / cp if (ep_dir / cp).exists() else resolve(cp))
        if not cover_path.exists():
            raise SystemExit(f"Cover image not found: {cover_path}")

    segments: list[Path] = []
    headers: list[dict] = []
    results: list[SceneResult] = []
    cues: list[Cue] = []
    t_global = 0.0

    # -- optional cover intro (still image with slow zoom) ------------------------------
    if cover_path:
        seg = work / "s00_cover_seg.mp4"
        ffmpeg(
            "-loop", "1", "-framerate", str(FPS), "-t", f"{COVER_SECONDS}", "-i", cover_path,
            "-f", "lavfi", "-t", f"{COVER_SECONDS}", "-i", "anullsrc=r=48000:cl=mono",
            "-filter_complex",
            f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"zoompan=z='min(zoom+0.0007,1.06)':d=1:s={W}x{H}:fps={FPS},format=yuv420p[v]",
            "-map", "[v]", "-map", "1:a", "-t", f"{COVER_SECONDS}", *h264_args(),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", seg, what="cover intro",
        )
        segments.append(seg)
        t_global = COVER_SECONDS

    # -- scenes --------------------------------------------------------------------------
    for i, sc in enumerate(scenes, 1):
        sid = sc["id"]
        sents = pick(sc.get("narration", {}), lang) or []
        if isinstance(sents, str):
            sents = [sents]
        _log(f"[{i}/{len(scenes)}] {sid}: {len(sents)} sentence(s)")

        # 1) narration audio, sentence by sentence (cached by text + voice)
        parts = [silence(tm["lead_in"], work / f"{sid}_lead.wav")]
        t = tm["lead_in"]
        sent_rec = []
        for j, s in enumerate(sents):
            wav = work / f"{sid}_{j:02d}_{_hash(s, voice.describe(lang))}.wav"
            if opts.force or not wav.exists():
                voice.say(s, lang, wav)
            d = duration(wav)
            sent_rec.append({"text": s, "start": round(t, 3), "end": round(t + d, 3)})
            if opts.captions:
                cues += cues_for_sentence(s, lang, t_global + t, t_global + t + d)
            parts.append(wav)
            t += d
            if j < len(sents) - 1:
                parts.append(silence(tm["gap"], work / f"{sid}_gap{j:02d}.wav"))
                t += tm["gap"]
        tail = max(tm["tail"], tm["min_scene"] - t - 0.0)
        parts.append(silence(tail, work / f"{sid}_tail.wav"))
        scene_wav = concat_wavs(parts, work / f"{sid}_audio.wav")
        secs = round(duration(scene_wav), 3)

        # 2) animation rendered to exactly that length (cached by code + text + length)
        txt = pick(sc.get("text", {}), lang) or {}
        scene_file = ep_dir / sc["script"]
        if not scene_file.exists():
            raise SystemExit(f"Scene script not found: {scene_file}")
        key = _hash(sc["script"], txt, round(secs, 2), lang, brand, _r_sources(ep_dir))
        raw = work / f"{sid}_anim.mp4"
        keyf = work / f"{sid}_anim.key"
        if opts.force or not raw.exists() or not keyf.exists() or keyf.read_text() != key:
            _log(f"      rendering {secs:.1f}s of animation in R ...")
            render_scene(cfg, scene_file=scene_file, episode_dir=ep_dir, lang=lang, seconds=secs,
                         txt=txt, brand=brand, out=raw, job_file=work / f"{sid}_job.json")
            keyf.write_text(key)
        else:
            _log("      animation unchanged, reusing")

        # 3) scene segment: uniform size/fps, padded to the narration length
        seg = work / f"{sid}_seg.mp4"
        ffmpeg(
            "-i", raw, "-i", scene_wav,
            "-filter_complex",
            f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=decrease,"
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={_hex(brand['colors']['bg'])},"
            f"tpad=stop_mode=clone:stop_duration=10,format=yuv420p[v]",
            "-map", "[v]", "-map", "1:a", "-t", f"{secs:.3f}", *h264_args(),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", seg, what=f"segment {sid}",
        )
        segments.append(seg)
        results.append(SceneResult(sid, round(t_global, 3), round(t_global + secs, 3), seg, scene_wav, sent_rec))
        if txt.get("title") or txt.get("subtitle"):
            headers.append({"scene": sid, "title": txt.get("title", ""), "subtitle": txt.get("subtitle", ""),
                            "start": round(t_global, 3), "end": round(t_global + secs, 3)})
        t_global += secs

    # -- join scenes ---------------------------------------------------------------------
    lst = work / "segments.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in segments), encoding="utf-8")
    joined = work / "joined.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined, what="join scenes")
    total = round(duration(joined), 3)

    # -- text cards, each confined to its layout zone and measured in R (correct Devanagari)
    lay = brand["layout"]
    cards: list[dict] = []
    if opts.brand_bar:
        cards.append({"file": str(work / "card_brand.png"), "kind": "brand", "lang": lang,
                      "text": pick(brand.get("tagline", ""), lang), "y": 0, "start": None, "end": None})
    if cover_path:
        cards.append({"file": str(work / "card_title.png"), "kind": "title", "lang": lang, "text": title,
                      "y": 0, "start": 0.0, "end": COVER_SECONDS})
    for h in headers:
        cards.append({"file": str(work / f"card_head_{h['scene']}.png"), "kind": "header", "lang": lang,
                      "scene": h["scene"], "title": h["title"], "subtitle": h["subtitle"],
                      "y": 0, "start": h["start"], "end": h["end"]})
    for k, c in enumerate(cues):
        cards.append({"file": str(work / f"card_cap_{k:03d}.png"), "kind": "caption", "lang": lang,
                      "text": c.text, "y": lay["caption"][1], "start": c.start, "end": c.end})
    if opts.show_boxes:
        cards.append({"file": str(work / "card_guides.png"), "kind": "guides", "lang": lang,
                      "y": 0, "start": None, "end": None})
    if cards:
        _log(f"rendering {len(cards)} text card(s) ...")
        report_file = work / "fit_report.json"
        render_cards(cfg, cards=cards, brand=brand, job_file=work / "cards_job.json", report=report_file)
        _report_fit(report_file)

    # -- final pass: overlays + loudness normalisation -------------------------------------
    stem = f"{ep['id']}_{lang}"
    final = OUTPUT_DIR / f"{stem}{'_boxes' if opts.show_boxes else ''}.mp4"
    inputs: list[str] = ["-i", str(joined)]
    chain, last, n = [], "0:v", 1
    for card in cards:
        inputs += ["-i", card["file"]]
        when = "" if card["start"] is None else f":enable='between(t,{card['start']:.3f},{card['end']:.3f})'"
        chain.append(f"[{last}][{n}:v]overlay=0:{card['y']}{when}[v{n}]")
        last, n = f"v{n}", n + 1
    chain.append(f"[{last}]format=yuv420p[vout]")
    chain.append("[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    ffmpeg(*inputs, "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "[aout]",
           *h264_args(), "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ac", "2",
           "-movflags", "+faststart", final, what="final render")

    # -- extras: SRT, thumbnail, manifest ---------------------------------------------------
    srt = write_srt(cues, OUTPUT_DIR / f"{stem}.srt") if cues else None
    thumb = OUTPUT_DIR / f"{stem}_cover.jpg"
    at = 1.0 if cover_path else min(total - 0.1, results[0].start + (results[0].end - results[0].start) * 0.8)
    ffmpeg("-ss", f"{at:.2f}", "-i", final, "-frames:v", "1", "-q:v", "2", thumb, what="thumbnail")

    manifest = {
        "schema": "ois-motion/episode@1",
        "generator": f"open-image-studio motion {__version__}",
        "id": ep["id"],
        "lang": lang,
        "title": title,
        "voice": voice.describe(lang),
        "width": W, "height": H, "fps": FPS,
        "duration": total,
        "video": final.name,
        "srt": srt.name if srt else None,
        "thumbnail": thumb.name,
        "cover_seconds": COVER_SECONDS if cover_path else 0,
        "scenes": [
            {"id": r.id, "start": r.start, "end": r.end, "sentences": r.sentences,
             "segment": str(r.segment.relative_to(BUILD_DIR.parent)),
             "audio": str(r.audio.relative_to(BUILD_DIR.parent))}
            for r in results
        ],
        "captions": [{"start": c.start, "end": c.end, "text": c.text} for c in cues],
    }
    (OUTPUT_DIR / f"{stem}.episode.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                                     encoding="utf-8")
    _log(f"done: {final}  ({total:.1f}s video, built in {time.time() - t0:.0f}s)")
    return final
