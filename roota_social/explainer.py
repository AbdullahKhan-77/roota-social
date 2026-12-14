"""SaaS explainer videos (9:16, ~40 s): a 3D DOM world (sharp UI text) + a WebGL layer
(Three.js: extruded 3D logo, depth particles, bloom), choreographed on a GSAP master timeline
and recorded frame by frame. Optional real motion blur: render at 60 fps, blend frame pairs to 30.

Scenes: cold open fly-through -> problem (register dump + pains) -> 3D logo reveal ->
isometric "how it works" pipeline -> product report UI -> four pillars -> logo + CTA.
"""
from __future__ import annotations

import functools
import html
import http.server
import json
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from .render import ROOT, load_brand
from .sfx import mix_audio

W, H = 1080, 1920

PIPELINES = {
    "product": [
        {"icon": "dump", "label": "Crash dump", "title": "Catch the crash", "detail": "The SDK writes a minidump the moment your C++ service fails."},
        {"icon": "symbols", "label": "Symbols", "title": "Make it readable", "detail": "PDB and DWARF symbols turn raw addresses back into your code."},
        {"icon": "forensics", "label": "Forensics", "title": "Find the why", "detail": "Registers and memory point to the bad value, not just the line."},
        {"icon": "packet", "label": "Evidence", "title": "Pack the evidence", "detail": "Crash type, bad value, where it was set. A few code slices, not your repo."},
        {"icon": "ai", "label": "Your AI", "title": "Your model writes the fix", "detail": "Your model, your keys, your servers. No AI markup."},
        {"icon": "verify", "label": "Verified", "title": "Prove it works", "detail": "Replay the crash, run tests and sanitizers. A human merges. (Night Guard, in development)"},
    ],
    "nightguard": [
        {"icon": "detect", "label": "Detect", "title": "2:07 AM: it crashes", "detail": "Night Guard sees the crash and groups it with the ones like it."},
        {"icon": "rollback", "label": "Protect", "title": "Keep users safe", "detail": "Only the rules your team wrote: rollback, a feature flag, or a restart."},
        {"icon": "dump", "label": "Reproduce", "title": "Rebuild it in a sandbox", "detail": "Same commit, same build. No production data unless you grant it."},
        {"icon": "forensics", "label": "Diagnose", "title": "Find the why", "detail": "Forensics name the bad value and where it was set."},
        {"icon": "ai", "label": "Fix", "title": "Your model writes a patch", "detail": "Using your AI, on your servers."},
        {"icon": "verify", "label": "Verify", "title": "PR waiting at 9 AM", "detail": "Crash replayed, tests and sanitizers pass. A human reviews and merges."},
    ],
}

DEFAULT = {
    "pipeline": "product",
    "signal": "SIGNAL 11 (SIGSEGV) at 0x60b82188d451",
    "open_time": "3:07 AM.", "open_line": "Production is down.", "open_hl": "down.",
    "service": "orders-api", "crash_fn": "ConnectionPool::acquire()",
    "problem_a": "C++ crashes tell you where.", "problem_b": "Not why.",
    "pains": ["Stripped release builds", "Can't reproduce it locally", "Minidumps need experts"],
    "meet_line": "AI crash debugging for C++. Your servers. Your AI.",
    "pipeline_kicker": "How Roota works",
    "report_kicker": "What you get",
    "evidence": [{"k": "Crash type", "v": "null pointer read"}, {"k": "Bad value", "v": "config->db == nullptr"},
                 {"k": "Set in", "v": "Config::init() config.cpp:88"}],
    "root_cause": "`init()` returns early when `DB_URL` is empty, so `db` is never set.",
    "diff": [{"op": "-", "code": "if (url.empty()) return;"}, {"op": "+", "code": "if (url.empty())"},
             {"op": "+", "code": "  throw ConfigError(\"DB_URL missing\");"}],
    "checks": ["Original crash replayed: gone", "214 / 214 tests pass", "ASan + UBSan clean"],
    "pr": "PR #128 · ready for human review",
    "pillars_title": "Why teams pick Roota", "pillars_hl": "Roota",
    "pillars": [{"title": "Why, not where", "detail": "The bad value and where it was set."},
                {"title": "Your servers", "detail": "Self-hosted. Air-gapped if you need it."},
                {"title": "Your AI", "detail": "Bring your own model. No AI markup."},
                {"title": "Proven fixes", "detail": "Tested before a human merges."}],
    "cta": "Join the waitlist",
}


def build_spec(post: dict, brand: dict) -> dict:
    v = {**DEFAULT, **{k: val for k, val in (post.get("visual") or {}).items() if val not in (None, "", [])}}
    v["steps"] = v.get("steps") or PIPELINES.get(v.get("pipeline", "product"), PIPELINES["product"])
    if v.get("pipeline") == "nightguard" and v["pipeline_kicker"] == DEFAULT["pipeline_kicker"]:
        v["pipeline_kicker"] = "Night Guard · in development"   # roadmap, never presented as shipped
    parts = str(v["root_cause"]).split("`")
    v["root_cause_html"] = "".join(f"<code>{html.escape(p)}</code>" if i % 2 else html.escape(p) for i, p in enumerate(parts))
    for p in v["pillars"]:   # two-line uppercase titles: break after the first word
        words = html.escape(p["title"]).split(" ", 1)
        p["title"] = words[0] + ("<br>" + words[1] if len(words) > 1 else "")
    v["cta"] = brand.get("cta") or "Join the waitlist"   # pre-launch: always the brand CTA
    return v


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _serve(root: Path):
    handler = functools.partial(_Quiet, directory=str(root))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


STUDIO_DEFAULT = {
    "service": "orders-api", "signal": "SIGSEGV at 0x60b82188d451",
    "intro_sub": "AI crash debugging for C++",
    "line1": "Every night, something breaks.", "line1_hl": "breaks.",
    "line2": "Deep in your C++ services.", "line2_hl": "C++",
    "line3": "The crash tells you where...",
    "line4": "but not why.", "line4_hl": "why.",
    "meet_line": "Your servers. Your AI. Proven fixes.", "meet_hl": "",
    "case1": "Roota finds the why, not just the line.", "case1_hl": "why,",
    "crashes": [{"title": "Null read in ConnectionPool::acquire()", "sig": "SIGSEGV", "svc": "orders-api", "n": "142"},
                {"title": "Use-after-free in Session::close()", "sig": "SIGSEGV", "svc": "gateway", "n": "31"},
                {"title": "Data race in OrderBook::match()", "sig": "TSan", "svc": "matching-engine", "n": "9"},
                {"title": "Abort in Ledger::commit()", "sig": "SIGABRT", "svc": "ledger", "n": "4"}],
    "ai_provider": "Azure OpenAI", "tokens": "1,840 tokens · $0.004",
    "case2": "Runs on your servers.", "case2_hl": "your",
    "case2b": "Uses your own AI.", "case2b_hl": "your",
    "providers": ["Azure OpenAI", "AWS Bedrock", "Anthropic", "Ollama (local)"],
    "brief": "1 crash fixed overnight. PR #128 is tested and waiting for your review.",
    "line5a": "Whatever you ship in C++,", "line5b": "know why it crashed.", "line5b_hl": "why",
    "cta_line": "Join the waitlist", "cta": "Join the waitlist",
}


def _record(template: str, ctx: dict, Wd: int, Hd: int, out_path: Path, preview, motion_blur: bool,
            seed: str, fmt: str = "explainer", voice: Path | None = None) -> Path:
    brand = load_brand()
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["j2", "html"]))
    base = dict(brand=brand, c=brand["colors"], f=brand["fonts"], fonts="/assets/fonts", logo=None, W=Wd, H=Hd,
                landscape=Wd > Hd, brand_json=json.dumps({k: brand.get(k) for k in ("name", "colors", "tagline", "tagline_highlight", "website", "cta", "handles")}).replace("</", "<\\/"))
    base.update(ctx)                                   # a channel (e.g. lessons) can bring its own brand and theme
    page_html = env.get_template(template).render(**base)
    cache = ROOT / ".cache"
    cache.mkdir(exist_ok=True)
    name = f"page_{abs(hash((template, Wd, Hd, seed))) % 10**8}.html"
    (cache / name).write_text(page_html, encoding="utf-8")
    return _capture(name, Wd, Hd, Path(out_path), preview, motion_blur, seed, fmt, voice)


def render_studio(post: dict, out_path: Path, aspect: str = "9:16", preview=None, motion_blur: bool = True) -> Path:
    """Light, reference-style SaaS explainer (calm kinetic type, devices, cursor, clay 3D)."""
    brand = load_brand()
    v = {**STUDIO_DEFAULT, **{k: val for k, val in (post.get("visual") or {}).items() if val not in (None, "", [])}}
    base = build_spec(post, brand)
    v["evidence"], v["diff"], v["root_cause_html"] = base["evidence"], base["diff"], base["root_cause_html"]
    v["cta"] = brand.get("cta") or "Join the waitlist"   # pre-launch: always the brand CTA
    v["cta_line"] = v["cta"]
    Wd, Hd = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    return _record("explainer/studio.html.j2", {"spec_json": json.dumps(v).replace("</", "<\\/")}, Wd, Hd,
                   out_path, preview, motion_blur, post.get("title") or "roota-studio")


def render_explainer(post: dict, out_path: Path, preview: list[float] | None = None,
                     motion_blur: bool = True) -> Path:
    brand = load_brand()
    spec = build_spec(post, brand)
    return _record("explainer/explainer.html.j2",
                   {"spec_json": json.dumps(spec).replace("</", "<\\/"),
                    "pill": (post.get("visual") or {}).get("pill", "How it works")},
                   W, H, out_path, preview, motion_blur, post.get("title") or "roota-explainer")


def _capture(name: str, Wd: int, Hd: int, out_path: Path, preview, motion_blur: bool, seed: str, fmt: str,
             voice: Path | None = None) -> Path:
    brand = load_brand()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    srv = _serve(ROOT)
    work = Path(tempfile.mkdtemp(prefix="roota_exp_"))
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            page = browser.new_page(viewport={"width": Wd, "height": Hd}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{srv.server_address[1]}/.cache/{name}")
            try:
                page.wait_for_function("window.__ready === true", timeout=30000)
            except Exception:
                raise RuntimeError("Explainer page failed to load: " + "; ".join(errors[:3]))
            page.evaluate("document.fonts.ready")
            page.evaluate("window.__fit && window.__fit()")
            if errors:
                raise RuntimeError("Explainer page error: " + errors[0])
            total = page.evaluate("window.__total")
            cues = [tuple(c) for c in page.evaluate("window.__cues")]
            if preview is not None:
                for t in preview:
                    page.evaluate("t => window.__seek(t)", t)
                    page.screenshot(path=str(out_path.with_name(f"{out_path.stem}_t{t:05.2f}.jpg")), type="jpeg", quality=90)
                browser.close()
                return out_path.parent
            fps_in = 60 if motion_blur else 30
            silent = work / "video.mp4"
            vf = "tmix=frames=2:weights='1 1',fps=30" if motion_blur else "fps=30"
            proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe",
                                     "-framerate", str(fps_in), "-c:v", "mjpeg", "-i", "-", "-vf", vf,
                                     "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                                     str(silent)], stdin=subprocess.PIPE)
            for f in range(int(round(total * fps_in))):
                page.evaluate("t => window.__seek(t)", f / fps_in)
                proc.stdin.write(page.screenshot(type="jpeg", quality=92))
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("ffmpeg failed while encoding the explainer")
            browser.close()
        tmp = out_path.with_name(out_path.stem + ".part.mp4")
        vcfg = brand.get("video") or {}
        mix_audio(silent, cues, round(total, 2), tmp, seed=seed,
                  music=vcfg.get("music") or None, ui=vcfg.get("ui_sounds", True), work=work, fmt=fmt, voice=voice)
        tmp.rename(out_path)
        return out_path
    finally:
        srv.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def render_cover(post: dict, out: Path, at: float = 13.0) -> Path:
    """A still of the 3D logo moment, used as the Reel cover and as the image fallback."""
    out = Path(out).resolve()
    shots = render_explainer(post, out.with_name("cover.mp4"), preview=[at])
    src = Path(shots) / f"cover_t{at:05.2f}.jpg"
    src.rename(out)
    return out


def render_any_explainer(post: dict, folder: Path) -> list[Path]:
    """Render the explainer in the style set in brand.yaml (video.explainer_style).
    narrated (default): voiceover film, random scenes, light/dark alternating -> video.mp4 + video_16x9.mp4 + image.jpg.
    studio: video.mp4 (9:16, Instagram) + video_16x9.mp4 (LinkedIn, X) + image.jpg cover.
    dark: video.mp4 (9:16) + image.jpg cover."""
    folder = Path(folder).resolve()
    style = (load_brand().get("video") or {}).get("explainer_style", "narrated")
    if style == "narrated":
        from .narrated import render_all
        out = render_all(post, folder)
        for tmp in ("voice.wav", "plan.json"):          # keep the repo small; both are rebuilt if needed
            (folder / tmp).unlink(missing_ok=True)
        return out
    if style == "dark":
        render_explainer(post, folder / "video.mp4")
        return [render_cover(post, folder / "image.jpg")]
    render_studio(post, folder / "video.mp4", aspect="9:16")
    render_studio(post, folder / "video_16x9.mp4", aspect="16:9")
    shots = render_studio(post, folder / "cover.mp4", aspect="9:16", preview=[17.6])
    (Path(shots) / "cover_t17.60.jpg").rename(folder / "image.jpg")
    return [folder / "image.jpg"]
