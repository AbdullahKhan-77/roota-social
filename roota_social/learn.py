"""Teaching channel: 90-150 s faceless story lessons (DSA, systems, C++, AI/ML, fundamentals), Instagram 9:16 only.

A lesson is a story told over ONE evolving picture, like the creators it is modelled on:
  chapters ("The problem", "The trick", ...) at the top, small subtitles at the bottom with key words coloured,
  and in the middle a few objects (a tree, an array, a database table, code, a formula, a counter ...)
  that are created once and then changed beat by beat as the narrator speaks.

lesson.json:
  {"title": "...", "beats": [
     {"chapter": "The problem",                  # optional: starts a new chapter (numbered automatically)
      "say": "You get the root of a binary tree.",
      "keys": ["root", "binary tree"],            # words coloured in the subtitle
      "do": [ {"op": "tree", "id": "t", "nodes": ["Rose","Ann","Ben"]},
              {"op": "visit", "id": "t", "at": [0], "when": "root"} ]}   # "when": the word it lands on
  ]}
The engine (templates/explainer/story.js) documents every op.

Folders:  lessons/drafts/<slug>/lesson.json   written by the AI (approved: false until you /approve)
          lessons/ready/<slug>/               rendered: video.mp4 (9:16), image.jpg, lesson.json
          lessons/published/<slug>/           after the "Today's lesson" issue went out
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

import yaml

from .explainer import _record
from .render import ROOT

CHANNEL = ROOT / "channels" / "learn.yaml"
LESSONS = ROOT / "lessons"
DRAFTS, READY, PUBLISHED = LESSONS / "drafts", LESSONS / "ready", LESSONS / "published"

CREATE = {"title", "tree", "array", "bars", "table", "code", "formula", "counter", "graph", "flow", "memory", "grid",
          "stack", "term", "card", "icons", "plot", "character"}
OPS3D = {"scene", "cast", "shot", "act", "walk", "look", "turn", "stand", "leave", "screen", "rack", "pop", "label", "packet", "say3d",
         "jump", "spin", "sparkle", "sun"}
START3D = {"scene", "shot", "cast"}       # land at the start of their beat unless given a "when"
LEAD, TAIL, MIN_BEAT, END_CARD = 0.18, 0.42, 1.8, 4.6


NAME = "learn"


def use(name: str) -> None:
    """Switch every path to another channel (channels/<name>.yaml): "learn" = Dexxplained, "kids" = the kids channel."""
    global NAME, CHANNEL, LESSONS, DRAFTS, READY, PUBLISHED
    NAME, CHANNEL = name, ROOT / "channels" / f"{name}.yaml"
    LESSONS = ROOT / (channel().get("folder") or "lessons")
    DRAFTS, READY, PUBLISHED = LESSONS / "drafts", LESSONS / "ready", LESSONS / "published"


def channel() -> dict:
    return yaml.safe_load(CHANNEL.read_text(encoding="utf-8")) or {}


def is_kids() -> bool:
    return channel().get("kind") == "kids"


def size() -> tuple[int, int]:
    return (1920, 1080) if channel().get("format") == "landscape" else (1080, 1920)


def _seed(lesson: dict) -> int:
    return int(hashlib.md5((lesson.get("title") or "lesson").encode()).hexdigest()[:8], 16)


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9+#]", "", w.lower())


def _keyset(keys) -> set[str]:
    out = set()
    for k in keys or []:
        for part in str(k).split():
            if _norm(part):
                out.add(_norm(part))
    return out


def _chunks(words: list[dict], max_chars: int = 26, max_words: int = 5) -> list[dict]:
    """Subtitle phrases: a few words each, broken after punctuation."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        if len(cur) >= max_words or len(text) >= max_chars or re.search(r"[.,;:?!]$", w["w"]):
            out.append(cur)
            cur = []
    if cur:
        if out and len(cur) == 1 and len(" ".join(x["w"] for x in out[-1] + cur)) <= max_chars + 8:
            out[-1] += cur
        else:
            out.append(cur)
    return [{"t0": c[0]["t"], "t1": c[-1]["t"] + 0.35, "words": [{"w": x["w"], "key": x["key"]} for x in c]} for c in out]


def _when(words: list[dict], when, after: float) -> float | None:
    """Time of the first word matching `when` (a word or phrase) at or after `after`."""
    if when is None:
        return None
    target = [_norm(p) for p in str(when).split() if _norm(p)]
    if not target:
        return None
    for i, w in enumerate(words):
        if w["t"] < after - 0.01:
            continue
        if all(i + j < len(words) and _norm(words[i + j]["w"]).startswith(target[j]) for j in range(len(target))):
            return w["t"]
    for w in words:                                    # fall back to any match in the beat
        if _norm(w["w"]).startswith(target[0]):
            return w["t"]
    return None


def time_ops(ops: list[dict], words: list[dict], s: float, d: float) -> list[dict]:
    """Give every op a time: its 'when' word if set, creation ops at the start, the rest spread over the words."""
    out, first = [], (words[0]["t"] if words else s + LEAD)
    last = words[-1]["t"] if words else s + d - TAIL
    free = [o for o in ops if o.get("when") is None and o.get("op") not in CREATE | START3D and o.get("op") != "clear"]
    k = 0
    for o in ops:
        o = dict(o)
        t = _when(words, o.get("when"), s)
        if t is None:
            if o.get("op") in START3D:
                t = s + (0.0 if o.get("op") == "scene" else 0.02)
            elif o.get("op") in CREATE or o.get("op") == "clear":
                t = s + 0.05 if o.get("op") == "clear" else max(s + 0.1, first - 0.25)
            else:
                n = len(free)
                frac = k / max(1, n) if n > 1 else 0.15
                t = first + (last - first) * frac
                k += 1
        o["t"] = round(t + float(o.get("delay") or 0), 3)
        out.append(o)
    return out


def _chapters(beats: list[dict]) -> list[list[int]]:
    out = []
    for i, b in enumerate(beats):
        if b.get("chapter") or not out:
            out.append([])
        out[-1].append(i)
    return out


def auto_clear(beats: list[dict]) -> list[dict]:
    """When a chapter starts, fade out whatever the new chapter doesn't use, so scenes never pile up."""
    beats = [dict(b) for b in beats]
    live: set[str] = set()
    for idx in _chapters(beats):
        used = {o.get("id") for i in idx for o in beats[i].get("do") or [] if o.get("op") not in CREATE and o.get("op") != "clear"}
        stale = sorted(x for x in live - used if x)
        first = beats[idx[0]]
        if stale and first.get("chapter") and not any(o.get("op") == "clear" and o.get("id") == "all" for o in first.get("do") or []):
            first["do"] = [{"op": "clear", "id": stale}] + list(first.get("do") or [])
        for i in idx:
            for o in beats[i].get("do") or []:
                if o.get("op") in CREATE and o.get("id"):
                    live.add(o["id"])
                elif o.get("op") == "clear":
                    ids = o.get("id")
                    live -= set(live) if ids in (None, "all") else set([ids] if isinstance(ids, str) else ids)
    return beats


def plan_lesson(lesson: dict, folder: Path) -> dict:
    """Voice every beat, time every word and op, add the follow card. Cached in folder/plan.json + voice.wav."""
    from . import voice as V
    folder = Path(folder)
    cache = folder / "plan.json"
    if cache.exists() and (folder / "voice.wav").exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    ch = channel()
    vname, speed = ch.get("voice") or "am_michael", float(ch.get("speed") or 1.0)
    narrator, voices = ch.get("narrator") or {"voice": vname, "speed": speed}, ch.get("voices") or {}
    clips, beats, t, n_chap = [], [], 0.35, 0
    src = [b for b in lesson.get("beats") or [] if str(b.get("say", "")).strip()]
    src = auto_clear(src)
    for bi in src:
        who = str(bi.get("who") or "").lower()
        if voices:                                     # kids: every character speaks in its own voice
            audio, wts = V.voiced(bi["say"], voices.get(who) or narrator)
        else:
            audio, wts = V.say(bi["say"], voice=vname, speed=speed)
        vdur = len(audio) / V.SR
        dur = max(LEAD + vdur + TAIL + float(bi.get("hold") or 0), MIN_BEAT)
        keys = _keyset(bi.get("keys"))
        words = [{"w": w, "t": round(t + LEAD + wt, 3), "key": _norm(w) in keys} for w, wt in wts]
        chap = None
        if bi.get("chapter"):
            n_chap += 1
            chap = {"n": n_chap, "label": str(bi["chapter"]), "kicker": str(bi.get("kicker") or lesson.get("kicker") or "")}
        ops = time_ops(bi.get("do") or [], words, t, dur)
        if who in voices:                              # mouth moves with the actual loudness of the line
            ops.append({"op": "speak", "who": who, "t": round(t + LEAD, 3), "d": round(vdur, 3), "env": V.envelope(audio),
                        **({"to": bi["to"]} if bi.get("to") else {})})
        beats.append({"s": round(t, 3), "d": round(dur, 3), "chapter": chap, "say": bi["say"], "who": who or None,
                      "chunks": [dict(c, who=who or None) for c in _chunks(words, *((40, 7) if voices else ()))], "ops": ops})
        clips.append((t + LEAD, audio))
        t += dur
    outro = lesson.get("outro") or ("See you next time, friends!" if voices else "Follow for a new lesson every weekday.")
    audio, wts = V.voiced(outro, narrator) if voices else V.say(outro, voice=vname, speed=speed)
    end = {"s": round(t + 0.2, 3), "d": round(max(END_CARD, len(audio) / V.SR + 1.6), 3)}
    clips.append((end["s"] + 0.5, audio))
    total = round(end["s"] + end["d"], 2)
    spec = {"total": total, "seed": _seed(lesson), "beats": beats, "end": end, "title": lesson.get("title"),
            "mode": "3d" if is_3d(lesson) else "2d", "kids": bool(voices), "cast": ch.get("cast"),
            "names": {k: k.title() for k in voices}}
    folder.mkdir(parents=True, exist_ok=True)
    V.write_track(clips, total, folder / "voice.wav")
    cache.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    return spec


def is_3d(lesson: dict) -> bool:
    return any(o.get("op") in OPS3D for b in lesson.get("beats") or [] for o in b.get("do") or [])


def _ctx(spec: dict) -> dict:
    ch = channel()
    brand_json = {"name": ch.get("name"), "tagline": ch.get("tagline"), "website": ch.get("handle"),
                  "handles": {"instagram": ch.get("handle")}, "cta": "Follow",
                  "avatar": ("/" + str(ch["avatar"]).lstrip("/")) if ch.get("avatar") else None, "accent": ch.get("name_accent")}
    return {"spec_json": json.dumps(spec).replace("</", "<\\/"),
            "brand_json": json.dumps(brand_json).replace("</", "<\\/"),
            "theme_json": json.dumps({"story": ch.get("colors") or {}}),
            "mark_json": json.dumps(str(ch.get("mark") or "")[:3] or None),
            "three": spec.get("mode") == "3d", "kids": bool(spec.get("kids"))}


def render_lesson(lesson: dict, folder: Path, preview=None, motion_blur: bool = True, out_name: str | None = None) -> Path:
    folder = Path(folder).resolve()
    spec = plan_lesson(lesson, folder)
    out = folder / (out_name or "video.mp4")
    if spec.get("mode") == "3d":
        motion_blur = False                    # 3D frames are slow to draw; 30 fps keeps a 100 s episode around 25 minutes
    w, h = size()
    return _record("explainer/story.html.j2", _ctx(spec), w, h, out, preview, motion_blur,
                   (lesson.get("title") or "lesson") + "story", fmt="kids" if spec.get("kids") else "lesson", voice=folder / "voice.wav")


MAX_MB = 45                                            # comfortably under GitHub's 100 MB file limit, fine for Instagram / YouTube


def shrink(video: Path, max_mb: float = MAX_MB) -> Path:
    """Re-encode the finished video at a sensible size (visually the same on a phone): CRF 23, capped bitrate,
    fast-start for streaming. If it is still too big, a second pass aims exactly under max_mb."""
    import subprocess
    video = Path(video)
    if not video.exists():
        return video
    tmp = video.with_name(video.stem + ".small.mp4")

    def enc(rate_args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-c:v", "libx264", "-preset", "medium", *rate_args,
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)], check=True)
    enc(["-crf", "23", "-maxrate", "6M", "-bufsize", "12M"])
    if tmp.stat().st_size > max_mb * 1e6:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                                   capture_output=True, text=True).stdout.strip() or 60)
        kbps = int(max_mb * 8e3 * 0.92 / dur - 128)
        enc(["-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.5)}k", "-bufsize", f"{kbps * 2}k"])
    before, after = video.stat().st_size / 1e6, tmp.stat().st_size / 1e6
    tmp.replace(video)
    print(f"  video {before:.0f} MB -> {after:.0f} MB")
    return video


def upload_video(folder: Path) -> str | None:
    """Put the video (and thumbnail) on a GitHub Release instead of committing it: no 100 MB limit, no repo bloat.
    Returns the download URL and writes it to video_url.txt (used by the publish issue)."""
    import subprocess
    folder = Path(folder)
    repo = os.getenv("GITHUB_REPOSITORY")
    video = folder / "video.mp4"
    if not (repo and video.exists() and (os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN"))):
        return None
    tag = f"{NAME}-{folder.name}"[:120]
    files = [str(video)] + [str(folder / f) for f in ("image.jpg",) if (folder / f).exists()]
    env = {**os.environ, "GH_TOKEN": os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")}
    have = subprocess.run(["gh", "release", "view", tag, "-R", repo], capture_output=True, env=env).returncode == 0
    if have:
        subprocess.run(["gh", "release", "upload", tag, *files, "--clobber", "-R", repo], check=True, env=env)
    else:
        subprocess.run(["gh", "release", "create", tag, *files, "-R", repo, "--title", folder.name, "--latest=false",
                        "--notes", "Rendered video for this lesson (kept here, not in the repo, because of GitHub's file size limit)."],
                       check=True, env=env)
    url = f"https://github.com/{repo}/releases/download/{tag}/video.mp4"
    (folder / "video_url.txt").write_text(url + "\n", encoding="utf-8")
    print("  uploaded", url)
    return url


def render_all(lesson: dict, folder: Path) -> Path:
    """The video + a cover image, then tidy the temporary voice files. The video is compressed and, on GitHub,
    uploaded to a Release (videos are not committed: .gitignore skips *.mp4 under the lesson folders)."""
    folder = Path(folder).resolve()
    render_lesson(lesson, folder)
    if channel().get("compress", True):                 # channels/<name>.yaml: compress: false keeps full quality
        shrink(folder / "video.mp4")
    spec = plan_lesson(lesson, folder)
    b = spec["beats"][0]
    at = round(min(b["s"] + b["d"] - 0.2, 3.0), 2)
    shots = render_lesson(lesson, folder, preview=[at], out_name="cover.mp4")
    (Path(shots) / f"cover_t{at:05.2f}.jpg").replace(folder / "image.jpg")
    try:
        make_thumbnail(lesson, folder, spec)            # designed cover; the plain frame above stays if this fails
    except Exception as e:                              # noqa: BLE001
        print("  thumbnail failed, keeping the video frame:", e)
    for tmp in ("voice.wav", "plan.json"):
        (folder / tmp).unlink(missing_ok=True)
    (folder / "cover.mp4").unlink(missing_ok=True)
    try:
        upload_video(folder)
    except Exception as e:                              # noqa: BLE001
        print("  upload to GitHub Releases failed (the video stays in the folder):", e)
    return folder


FACE = {"shocked": "open", "happy": "grin", "think": "flat", "point": "smile", "explain": "open", "facepalm": "frown",
        "shrug": "flat", "wave": "grin", "sad": "frown", "cross": "flat", "idle": "grin"}


def _thumb_spec(lesson: dict) -> dict:
    """Thumbnail text from the script, with sensible fallbacks."""
    th = dict(lesson.get("thumbnail") or {})
    th = {k: str(v).strip() for k, v in th.items() if v not in (None, "")}
    if not (th.get("after") or th.get("line")):
        th["line"] = (lesson.get("kicker") or lesson.get("title") or "")[:28]
    th.setdefault("label", (lesson.get("kicker") or "")[:22])
    for k, n in (("label", 22), ("before", 12), ("after", 8), ("after_unit", 12), ("line", 30)):
        if th.get(k):
            th[k] = th[k][:n]
    who = th.get("who", "dex").lower()
    th["who"] = who if who in ("dex", "maya", "ben", "zoe", "vex") else "dex"
    th["pose"] = th.get("pose", "shocked") if th.get("pose", "shocked") in FACE else "shocked"
    return th


def make_thumbnail(lesson: dict, folder: Path, spec: dict | None = None) -> Path:
    """A designed 1080x1920 cover: big text hook + a posed 3D character over a blurred frame of the episode."""
    import html
    import shutil
    import subprocess
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from playwright.sync_api import sync_playwright
    from .explainer import _serve
    folder = Path(folder).resolve()
    th, ch = _thumb_spec(lesson), channel()
    work = ROOT / ".cache" / ("thumb_" + slug(lesson.get("title") or "x"))
    work.mkdir(parents=True, exist_ok=True)
    rel = "/" + work.relative_to(ROOT).as_posix()
    at = 2.0
    if spec:                                            # a frame from the first 3D scene, a second into it
        for b in spec.get("beats") or []:
            if any(o.get("op") in ("scene", "cast") for o in b.get("ops") or []):
                at = b["s"] + min(1.5, b["d"] / 2)
                break
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(folder / "video.mp4"), "-frames:v", "1",
                    str(work / "bg.jpg")], check=True)
    line = html.escape(th.get("line", ""))
    words = line.split()
    if len(words) > 1:                                  # colour the last word, wordmark style
        words[-1] = f"<b>{words[-1]}</b>"
        line = " ".join(words)
    name = html.escape(str(ch.get("name") or ""))
    acc = str(ch.get("name_accent") or "")
    name_html = f"<b>{html.escape(acc)}</b>{name[len(acc):]}" if acc and name.startswith(acc) else name
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["j2", "html"]))
    page = env.get_template("explainer/thumb.html.j2").render(
        th=th, bg=f"{rel}/bg.jpg", char=f"{rel}/char.png", line_html=line, name_html=name_html,
        avatar=("/" + str(ch["avatar"]).lstrip("/")) if ch.get("avatar") else None)
    (work / "thumb.html").write_text(page, encoding="utf-8")
    srv = _serve(ROOT)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            port = srv.server_address[1]
            pg = b.new_page(viewport={"width": 1200, "height": 1200})
            pg.goto(f"http://127.0.0.1:{port}/templates/explainer/avatar.html?who={th['who']}&pose={th['pose']}"
                    f"&face={FACE[th['pose']]}&frame=bust&ry=-0.25")
            pg.wait_for_function("window.__ready === true", timeout=90000)
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(work / "char.png"), omit_background=True)
            pg = b.new_page(viewport={"width": 1080, "height": 1920})
            pg.goto(f"http://127.0.0.1:{port}{rel}/thumb.html")
            pg.wait_for_function("window.__ready === true", timeout=60000)
            pg.screenshot(path=str(folder / "image.jpg"), type="jpeg", quality=92)
            b.close()
    finally:
        srv.shutdown()
        shutil.rmtree(work, ignore_errors=True)
    return folder / "image.jpg"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "lesson"


def remix(lesson: dict, folder: Path) -> Path:
    """Redo only the sound of a rendered lesson (new music bed / levels) without re-rendering the picture."""
    import subprocess
    import tempfile
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from playwright.sync_api import sync_playwright
    from .explainer import _serve
    from .render import load_brand
    from .sfx import mix_audio
    folder = Path(folder).resolve()
    video = folder / "video.mp4"
    spec = plan_lesson(lesson, folder)
    brand = load_brand()
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["j2", "html"]))
    page_html = env.get_template("explainer/story.html.j2").render(fonts="/assets/fonts", W=1080, H=1920, **_ctx(spec))
    (ROOT / ".cache").mkdir(exist_ok=True)
    (ROOT / ".cache" / "remix.html").write_text(page_html, encoding="utf-8")
    srv = _serve(ROOT)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1080, "height": 1920})
            pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/.cache/remix.html")
            pg.wait_for_function("window.__ready === true", timeout=30000)
            cues, total = [tuple(c) for c in pg.evaluate("window.__cues")], pg.evaluate("window.__total")
            b.close()
    finally:
        srv.shutdown()
    work = Path(tempfile.mkdtemp(prefix="remix_"))
    silent = work / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-map", "0:v", "-c", "copy", str(silent)], check=True)
    tmp = folder / "video.part.mp4"
    mix_audio(silent, cues, round(total, 2), tmp, seed=(lesson.get("title") or "lesson") + "story", work=work,
              fmt="lesson", voice=folder / "voice.wav", ui=(brand.get("video") or {}).get("ui_sounds", True))
    tmp.replace(video)
    for x in ("voice.wav", "plan.json"):
        (folder / x).unlink(missing_ok=True)
    return video
