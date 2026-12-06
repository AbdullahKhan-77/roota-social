"""Motion-designed brand videos (1080x1920, 30 fps) for Instagram Reels and LinkedIn.

Each post becomes a short scored film built from Roota's own visual language
(the website's on-call lock screen, notification cards, cream evidence card):

  crash_fix : lock-screen alert -> stack trace scan ("crashed here") -> evidence packet (why)
              -> diff + verification checks (proof) -> logo resolve
  hook      : lock-screen alert -> kinetic headline -> logo resolve
  stat/note : kinetic stat or founder quote -> logo resolve
  carousel  : cover -> one scene per point -> logo resolve

Rendering: HTML/CSS animations on a deterministic timeline. Every frame is seeked exactly
and screenshotted, piped to ffmpeg (one file per scene), joined losslessly, then the
procedural sound design (sfx.py) and optional music are mixed in.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from .render import ROOT, _hl_bold, _hl_code, _syntax, load_brand
from .sfx import mix_audio

W, H, FPS = 1080, 1920, 30
ENC = ["-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def _split_hl(text: str, phrase: str | None) -> list[tuple[str, bool]]:
    text = text or ""
    if phrase and phrase in text:
        a, b = text.split(phrase, 1)
        return [(w, False) for w in a.split()] + [(w, True) for w in phrase.split()] + [(w, False) for w in b.split()]
    return [(w, False) for w in text.split()]


def _size(text: str) -> int:
    n = len(text or "")
    return 210 if n <= 18 else 180 if n <= 32 else 156 if n <= 50 else 132 if n <= 75 else 112


def _lines_est(text: str, size: int) -> int:
    chars_per_line = max(6, int(912 / (size * 0.42)))
    return max(1, -(-len(text) // chars_per_line))


# ---------------------------------------------------------------- scene builders
# Each returns a dict for the template plus "cues": [(seconds, sound)] for the score.

def lock(service: str, signal: str, time: str = "3:07", day: str = "Tuesday"):
    return dict(type="lock", time=time, day=day, service=service, signal=signal, t_alert=0.55, t_dim=0.95,
                dur=2.6, cues=[(0.5, "whoosh_soft"), (0.58, "alert")])


def title(kicker: str, headline: str, highlight: str = "", subline: str = ""):
    size = _size(headline)
    lines = _lines_est(headline, size)
    t_sub = 0.3 + lines * 0.11 + 0.45
    dur = round(max(2.6, t_sub + (1.6 + len(subline) / 45 if subline else 1.3)), 2)
    cues = [(0.3 + i * 0.11, "impact_soft" if i < lines - 1 else "impact") for i in range(lines)]
    return dict(type="title", kicker=kicker, headline=headline, highlight=highlight, subline=subline,
                size=size, t_sub=round(t_sub, 2), dur=min(dur, 5.5), cues=cues)


def trace(kicker: str, trace_title: str, lines: list[str], culprit: int, caption: str = "", caption_hl: str = ""):
    culprit = max(0, min(culprit, len(lines) - 1))
    start = round(0.55 + len(lines) * 0.08 + 0.35, 2)
    step = 0.24
    t_hit = round(start + culprit * step + 0.3, 2)
    cues = [(0.2, "whoosh_soft")] + [(start + i * step, "tick") for i in range(culprit + 1)] + [(t_hit, "red")]
    if caption:
        cues.append((t_hit + 0.45, "impact_soft"))
    return dict(type="trace", kicker=kicker, trace_title=trace_title, lines=lines, culprit=culprit,
                caption=caption, caption_hl=caption_hl, push=1.06, t_hit=t_hit,
                dur=round(t_hit + (2.6 if caption else 1.7), 2), cues=cues,
                scan={"start": start, "step": step, "culprit": culprit, "hit": t_hit})


def why(crash_type: str, short_cause: str, evidence: list[dict], root_cause: str):
    t_card = 1.0
    ev = [{**e, "t": round(1.45 + i * 0.32, 2)} for i, e in enumerate(evidence[:3])]
    t_cause = round((ev[-1]["t"] if ev else 1.4) + 0.45, 2)
    cues = [(0.25, "ping"), (t_card, "whoosh_soft")] + [(e["t"], "row") for e in ev]
    return dict(type="why", crash_type=crash_type, short_cause=short_cause, evidence=ev, root_cause=root_cause,
                t_card=t_card, t_cause=t_cause, dur=round(t_cause + 2.0, 2), cues=cues)


def proof(kicker: str, file_ref: str, diff: list[dict], language: str, checks: list[str], cps: int = 38):
    t, out, cues = 1.0, [], [(0.2, "whoosh_soft")]
    for d in diff:
        out.append({**d, "t": round(t, 2)})
        if d["op"] == "-":
            cues.append((t, "tick"))
            t += 0.4
        else:
            n = len(d["code"])
            cues += [(t + k / cps, "type") for k in range(0, n, 2)]
            t += n / cps + 0.15
    ck = []
    for i, c in enumerate(checks[:3]):
        ck.append({"text": c, "t": round(t + 0.25 + i * 0.38, 2)})
        cues.append((t + 0.25 + i * 0.38, f"chime{i}"))
    t_pr = round((ck[-1]["t"] if ck else t) + 0.55, 2)
    cues.append((t_pr, "success"))
    return dict(type="proof", kicker=kicker, file_ref=file_ref, diff=out, language=language, cps=cps,
                checks=ck, t_pr=t_pr, dur=round(t_pr + 1.6, 2), cues=cues)


def outro(brand: dict, cta: str | None = None):
    t_cta = 2.85
    return dict(type="outro", tagline=brand["tagline"], tagline_hl=brand.get("tagline_highlight", ""),
                subtagline=brand.get("subtagline", ""), cta=brand.get("cta") or "Join the waitlist",
                t_cta=t_cta, dur=4.3, last=True,
                cues=[(0.15, "swell"), (0.7, "pop"), (1.15, "whoosh_soft"), (1.75, "impact_soft"),
                      (1.88, "impact"), (t_cta, "cta")])


def scenes_for(post: dict, brand: dict) -> list[dict]:
    fmt, v = post["format"], post["visual"]
    if fmt == "crash_fix":
        ev = v.get("evidence") or []
        sc = [lock(v.get("service", "prod service crashed"), v.get("signal", "SIGNAL 11 (SIGSEGV)")),
              trace(v.get("kicker", "The crash"), v.get("trace_title", ""), v["trace_lines"][:5],
                    v.get("culprit_index", 0), caption=v.get("title", ""), caption_hl=v.get("highlight", "")),
              why(ev[0]["v"] if ev else "crash", v.get("short_cause", ""), ev, v.get("root_cause", "")),
              proof("Proven, not guessed", v.get("file_ref", ""), v["fix_diff"], v.get("language", "cpp"),
                    v.get("verify") or ["Original crash replayed: no longer occurs", "Test suite passes", "ASan + UBSan clean"])]
    elif fmt == "hook":
        sc = []
        if v.get("terminal_line"):
            sc.append(lock(v.get("alert_title", "prod service crashed"), v["terminal_line"],
                           (v.get("alert_time") or "3:07 AM").split()[0]))
        sc.append(title(v.get("kicker", ""), v["headline"], v.get("highlight", ""), v.get("subline", "")))
    elif fmt == "stat":
        n = len(str(v["number"]))
        nb = len(v.get("bars") or [])
        t_bars = 1.75
        t_ctx = round(t_bars + nb * 0.18 + (0.5 if nb else 0), 2)
        sc = [dict(type="stat", kicker=v.get("kicker", ""), number=str(v["number"]), label=v["label"],
                   context=v.get("context", ""), bars=v.get("bars") or [], size=420 if n <= 3 else 330 if n <= 5 else 240,
                   t_bars=t_bars, t_ctx=t_ctx, dur=round(t_ctx + 2.4, 2),
                   cues=[(0.3, "impact"), (1.0, "impact_soft")] + [(t_bars + 0.15 + i * 0.18, "whoosh_soft") for i in range(nb)])]
    elif fmt == "note":
        q = v["quote"]
        size = 120 if len(q) < 80 else 100 if len(q) < 130 else 84
        lines = _lines_est(q, size)
        t_who = round(0.45 + lines * 0.16 + 0.6, 2)
        sc = [dict(type="quote", kicker=v.get("kicker", ""), quote=q, highlight=v.get("highlight", ""), size=size,
                   initials=v.get("initials", "AK"), author=v.get("author", "Abdullah Khan"),
                   role=v.get("role", f"Founder, {brand['name']}"), t_who=t_who, dur=round(t_who + 1.6 + len(q) / 60, 2),
                   cues=[(0.25, "pop")] + [(0.45 + i * 0.16, "impact_soft") for i in range(lines)])]
    elif fmt == "carousel":
        sc, cta = [], None
        for sl in v["slides"]:
            if sl["type"] == "cover":
                sc.append(title(sl.get("kicker", ""), sl["headline"], sl.get("highlight", ""), sl.get("subline", "")))
            elif sl["type"] == "point":
                size = 150 if len(sl["title"]) < 22 else 124
                lines = _lines_est(sl["title"], size)
                t_body = round(0.35 + lines * 0.11 + 0.4, 2)
                code = sl.get("code") or []
                t_code = round(t_body + 0.5, 2)
                dur = t_body + 1.3 + len(sl.get("body", "")) / 50 + (0.6 + 0.12 * len(code) if code else 0)
                sc.append(dict(type="point", n=sl.get("n", len(sc)), title=sl["title"], highlight=sl.get("highlight", ""),
                               body=sl.get("body", ""), code=code, language=sl.get("language", "cpp"), size=size,
                               t_body=t_body, t_code=t_code, dur=round(min(dur, 5.5), 2),
                               cues=[(0.15, "impact_soft"), (0.35, "impact_soft")] + ([(t_code, "whoosh_soft")] if code else [])))
            elif sl["type"] == "cta":
                cta = sl.get("cta")
        sc.append(outro(brand, cta))
        return sc
    else:
        raise ValueError(fmt)
    sc.append(outro(brand))
    return sc


# ---------------------------------------------------------------- rendering

def _env() -> Environment:
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["j2", "html"]))
    env.filters.update(split_hl=_split_hl, hl_bold=_hl_bold, hl_code=_hl_code, syntax=_syntax)
    return env


def _lex_map(scene: dict) -> str:
    lang = scene.get("language")
    m = {d["code"]: str(_syntax(d["code"], lang)) for d in scene.get("diff", [])} if lang else {}
    return json.dumps(m).replace("</", "<\\/")


def _ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def render_video(post: dict, out_path: Path, preview_frames: list[float] | None = None) -> Path:
    """Render the full video. With preview_frames (seconds on the whole timeline) only those
    stills are written next to out_path: a fast check before a full render."""
    brand = load_brand()
    env = _env()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scenes = scenes_for(post, brand)
    total = round(sum(s["dur"] for s in scenes), 2)
    v = post["visual"]
    logo = brand.get("logo_path")
    work = Path(tempfile.mkdtemp(prefix="roota_vid_"))
    files, cues = [], []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            start = 0.0
            for i, s in enumerate(scenes):
                html = env.get_template("video/scene.html.j2").render(
                    s=s, brand=brand, c=brand["colors"], f=brand["fonts"], pill=v.get("pill"),
                    fonts=(ROOT / "assets" / "fonts").as_uri(), logo=(ROOT / logo).as_uri() if logo else None,
                    dur=s["dur"], first=(i == 0), last=bool(s.get("last")), code_size=30,
                    lex_json=_lex_map(s), scan_json=json.dumps(s.get("scan")))
                hp = work / f"scene_{i}.html"
                hp.write_text(html, encoding="utf-8")
                page.goto(hp.as_uri())
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(120)
                page.evaluate("__fit()")
                cues += [(start + t, name) for t, name in s.get("cues", [])]
                if i < len(scenes) - 1:
                    cues.append((start + s["dur"] - 0.5, "whoosh"))
                if preview_frames is not None:
                    for gt in preview_frames:
                        if start <= gt < start + s["dur"]:
                            page.evaluate("([t,g]) => __seek(t,g)", [gt - start, gt])
                            page.screenshot(path=str(out_path.with_name(f"{out_path.stem}_t{gt:05.2f}.jpg")),
                                            type="jpeg", quality=92)
                    start += s["dur"]
                    continue
                tmp = work / f"scene_{i}.part.mp4"
                proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe",
                                         "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-", *ENC, str(tmp)],
                                        stdin=subprocess.PIPE)
                for f in range(int(round(s["dur"] * FPS))):
                    t = f / FPS
                    page.evaluate("([t,g]) => __seek(t,g)", [t, start + t])
                    proc.stdin.write(page.screenshot(type="jpeg", quality=92))
                proc.stdin.close()
                if proc.wait() != 0:
                    raise RuntimeError(f"ffmpeg failed on scene {i}")
                final = work / f"scene_{i}.mp4"
                tmp.rename(final)
                files.append(final)
                start += s["dur"]
            browser.close()
        if preview_frames is not None:
            return out_path.parent

        lst = work / "list.txt"
        lst.write_text("".join(f"file '{f}'\n" for f in files), encoding="utf-8")
        joined = work / "joined.mp4"
        _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined))

        vcfg = brand.get("video") or {}
        tmp_out = out_path.with_name(out_path.stem + ".part.mp4")
        mix_audio(joined, cues, total, tmp_out, seed=post.get("title") or post.get("id", "roota"),
                  music=vcfg.get("music") or None, ui=vcfg.get("ui_sounds", True), work=work, fmt=post.get("format"))
        tmp_out.rename(out_path)
        return out_path
    finally:
        shutil.rmtree(work, ignore_errors=True)


def wants_video(post: dict) -> bool:
    cfg = load_brand().get("video") or {}
    return bool(cfg.get("enabled", True)) and post["format"] in cfg.get("formats", ["crash_fix", "hook", "stat", "note", "carousel"])


def timeline_cues(post: dict, brand: dict) -> tuple[list[tuple[float, str]], float]:
    """The same sound cues render_video uses, without rendering any frames."""
    scenes = scenes_for(post, brand)
    cues, start = [], 0.0
    for i, s in enumerate(scenes):
        cues += [(start + t, n) for t, n in s.get("cues", [])]
        start += s["dur"]
    return cues, round(start, 2)


def rescore(post: dict, video_path: Path, music: str | None = None) -> Path:
    """Replace the soundtrack of an already-rendered video (seconds, no re-render)."""
    brand = load_brand()
    vcfg = brand.get("video") or {}
    cues, total = timeline_cues(post, brand)
    video_path = Path(video_path).resolve()
    work = Path(tempfile.mkdtemp(prefix="roota_aud_"))
    try:
        tmp = work / "out.mp4"
        mix_audio(video_path, cues, total, tmp, seed=post.get("title") or post.get("id", "roota"),
                  music=music or vcfg.get("music") or None, ui=vcfg.get("ui_sounds", True), work=work,
                  fmt=post.get("format"))
        shutil.move(str(tmp), video_path)
        return video_path
    finally:
        shutil.rmtree(work, ignore_errors=True)
