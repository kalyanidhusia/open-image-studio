"""Caption chunking and SRT writing.

We generate the narration ourselves, one sentence at a time, so every sentence's start
and end time is known exactly. Long sentences are split into short on-screen chunks and
their time is shared out by character count. No speech recognition needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Max characters per caption chunk (about two lines on a 1080-px-wide phone frame).
MAX_CHARS = {"en": 58, "hi": 48}


@dataclass
class Cue:
    start: float
    end: float
    text: str


def chunk_sentence(text: str, lang: str) -> list[str]:
    limit = MAX_CHARS.get(lang, 60)
    words, chunks, cur = text.split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) > limit and cur:
            chunks.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        chunks.append(cur)
    # avoid a lonely last word
    if len(chunks) > 1 and len(chunks[-1].split()) == 1:
        chunks[-2] = f"{chunks[-2]} {chunks[-1]}"
        chunks.pop()
    return chunks


def cues_for_sentence(text: str, lang: str, start: float, end: float) -> list[Cue]:
    chunks = chunk_sentence(text, lang)
    total = sum(len(c) for c in chunks) or 1
    cues, t = [], start
    for c in chunks:
        dt = (end - start) * len(c) / total
        cues.append(Cue(round(t, 3), round(t + dt, 3), c))
        t += dt
    return cues


def _ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues: list[Cue], path: Path) -> Path:
    lines = []
    for i, c in enumerate(cues, 1):
        lines += [str(i), f"{_ts(c.start)} --> {_ts(c.end)}", c.text, ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
