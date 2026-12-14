"""Teaching channel: 90-120 s faceless lessons (DSA, systems, C++, AI/ML, fundamentals) with an AI narrator.

A lesson is a list of beats written by the AI. Each beat has what the narrator says and a scene type with its
data (code walkthrough, array with pointers, tree, flow, memory, Big-O, compare, quiz, recap ...).
The same film engine as the Roota explainers renders it in the channel's own brand and voice.

Folders:  lessons/drafts/<slug>/lesson.json   written by the AI (approved: false until you /approve)
          lessons/ready/<slug>/               rendered: video.mp4 (9:16), video_16x9.mp4, image.jpg, lesson.json
          lessons/published/<slug>/           after the "Today's lesson" issue went out
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

import yaml

from .explainer import _record
from .narrated import _chunks, _hl_words
from .render import ROOT

CHANNEL = ROOT / "channels" / "learn.yaml"
LESSONS = ROOT / "lessons"
DRAFTS, READY, PUBLISHED = LESSONS / "drafts", LESSONS / "ready", LESSONS / "published"

FULL = {"title", "kinetic", "follow", "quiz"}                     # scenes whose words fill the screen
MIN_DUR = {"title": 3.6, "definition": 5.0, "steps": 4.8, "code": 6.0, "compare": 5.6, "flow": 5.0, "array": 5.6,
           "tree": 5.6, "stack": 5.0, "memory": 6.0, "bigo": 5.0, "quiz": 7.0, "recap": 4.8, "follow": 4.2, "kinetic": 2.6}
TYPE_ALIAS = {"tree": "tree_lesson"}
LEAD, TAIL = 0.35, 0.55


def channel() -> dict:
    return yaml.safe_load(CHANNEL.read_text(encoding="utf-8")) or {}


def _seed(lesson: dict) -> int:
    return int(hashlib.md5((lesson.get("title") or "lesson").encode()).hexdigest()[:8], 16)


def plan_lesson(lesson: dict, folder: Path) -> dict:
    """Voice every beat, time every word, add the follow end card. Cached in folder/plan.json + voice.wav."""
    from . import voice as V
    folder = Path(folder)
    cache = folder / "plan.json"
    if cache.exists() and (folder / "voice.wav").exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    ch = channel()
    rng = random.Random(_seed(lesson))
    beats_in = [b for b in lesson.get("beats") or [] if str(b.get("say", "")).strip()]
    beats_in.append({"type": "follow", "say": lesson.get("outro") or f"Follow {ch.get('name', '')} for a new lesson every weekday."})
    flips = set(rng.sample(range(1, max(2, len(beats_in) - 1)), k=min(2, max(0, len(beats_in) - 3)))) if len(beats_in) > 4 else set()
    clips, beats, t = [], [], 0.25
    for i, bi in enumerate(beats_in):
        typ = bi.get("type") or "kinetic"
        audio, wts = V.say(bi["say"], voice=ch.get("voice") or "am_michael", speed=float(ch.get("speed") or 1.0))
        vdur = len(audio) / V.SR
        dur = max(LEAD + vdur + TAIL, MIN_DUR.get(typ, 3.0))
        hl = _hl_words(bi["say"], bi.get("hl"))
        words = [{"w": w, "t": round(t + LEAD + wt, 3), "hl": j in hl} for j, (w, wt) in enumerate(wts)]
        beats.append({"slot": f"b{i}", "type": TYPE_ALIAS.get(typ, typ), "s": round(t, 3), "d": round(dur, 3),
                      "inv": i in flips and typ not in ("title", "follow", "code"),
                      "variant": rng.randint(0, 99), "trans": rng.choice(["blur", "whip", "zoom", "rise", "blur", "iris"]),
                      "chunks": _chunks(words, 7 if typ in FULL else 6), "say": bi["say"],
                      "data": {k: v for k, v in bi.items() if k not in ("say", "hl", "type")}})
        clips.append((t + LEAD, audio))
        t += dur
    total = round(t + 0.4, 2)
    spec = {"theme": lesson.get("theme") or "dark", "total": total, "beats": beats, "seed": _seed(lesson),
            "icons": ["cpu", "branch", "terminal", "server", "file", "spark", "lock", "check"]}
    folder.mkdir(parents=True, exist_ok=True)
    V.write_track(clips, total, folder / "voice.wav")
    cache.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    return spec


def _ctx(spec: dict) -> dict:
    ch = channel()
    brand_json = {"name": ch.get("name"), "tagline": ch.get("tagline"), "website": ch.get("handle"),
                  "handles": {"instagram": ch.get("handle")}, "cta": "Follow"}
    return {"spec_json": json.dumps(spec).replace("</", "<\\/"),
            "brand_json": json.dumps(brand_json).replace("</", "<\\/"),
            "theme_json": json.dumps(ch.get("palette") or {}),
            "mark_json": json.dumps(str(ch.get("mark") or "")[:3] or None),
            "scripts": ["narrated_scenes.js", "learn_scenes.js", "narrated_run.js"]}


def render_lesson(lesson: dict, folder: Path, aspect: str = "9:16", preview=None, motion_blur: bool = True,
                  out_name: str | None = None) -> Path:
    folder = Path(folder).resolve()
    spec = plan_lesson(lesson, folder)
    Wd, Hd = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    out = folder / (out_name or ("video_16x9.mp4" if aspect == "16:9" else "video.mp4"))
    return _record("explainer/narrated.html.j2", _ctx(spec), Wd, Hd, out, preview, motion_blur,
                   (lesson.get("title") or "lesson") + aspect, fmt="explainer", voice=folder / "voice.wav")


def render_all(lesson: dict, folder: Path) -> Path:
    """9:16 + 16:9 + cover, then tidy the temporary voice files."""
    folder = Path(folder).resolve()
    render_lesson(lesson, folder, "9:16")
    render_lesson(lesson, folder, "16:9")
    spec = plan_lesson(lesson, folder)
    b = spec["beats"][0]
    at = round(b["s"] + min(b["d"] - .3, 2.6), 2)
    shots = render_lesson(lesson, folder, "9:16", preview=[at], out_name="cover.mp4")
    (Path(shots) / f"cover_t{at:05.2f}.jpg").replace(folder / "image.jpg")
    for tmp in ("voice.wav", "plan.json"):
        (folder / tmp).unlink(missing_ok=True)
    return folder


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "lesson"
