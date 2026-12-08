"""Narrated explainer films (the style of the motion-designer references):
a female voiceover reads the script and the words appear on screen as she says them, between
product moments (3D tilted dashboard with a cursor, prompt box, phone, code editor), diagrams
(hub, tree, orbit, chart, converging lines), pills and chips, a logo reveal and a typed URL CTA.

Every film is different: for each story beat a scene type is drawn from a library, with random variants
(text animation, decoration, layout, transition, icons, glow positions). The theme alternates light/dark
per explainer, and 1-2 scenes flip to the opposite theme for contrast, like the references.

Outputs per post: video.mp4 (9:16), video_16x9.mp4 (16:9), image.jpg (cover). Both cuts share one plan
and one voice track (plan.json + voice.wav cached in the post folder).
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

from .explainer import _record
from .render import load_brand

# story beats -> scene types that can show them (first match not used yet wins after shuffling)
SLOTS = [
    ("hook", ["kinetic", "glitch", "code", "kinetic"]),
    ("problem", ["pills_x", "kinetic", "code"]),
    ("cost", ["chart", "kinetic", "pills_x"]),
    ("reveal", ["logo_reveal", "toggle", "logo_reveal"]),
    ("how", ["tree", "hub", "bars", "chips_wall"]),
    ("product", ["dashboard", "prompt", "phone"]),
    ("features", ["orbit", "float_icons", "chips_wall", "sticker"]),
    ("vision", ["kinetic", "converge"]),
    ("cta", ["cta_url"]),
]
MIN_DUR = {"screen": 6.0, "dashboard": 6.0, "prompt": 6.0, "phone": 5.6, "code": 5.0, "tree": 5.2, "hub": 4.8, "orbit": 5.0,
           "bars": 4.6, "chips_wall": 4.6, "chart": 4.4, "pills_x": 4.2, "toggle": 4.8, "logo_reveal": 3.8,
           "float_icons": 4.4, "sticker": 3.8, "converge": 4.4, "cta_url": 5.2, "kinetic": 2.6, "glitch": 3.0}
LEAD, TAIL, OUTRO = 0.35, 0.6, 2.8
ICONS = ["bug", "server", "lock", "cpu", "branch", "check", "terminal", "shield", "file", "spark"]

DEFAULT_SCRIPT = {
    "service": "orders-api", "signal": "SIGSEGV at 0x60b82188d451", "crash_fn": "ConnectionPool::acquire()",
    "hook": {"say": "It's 3 AM, and your C++ service just crashed.", "hl": "crashed."},
    "problem": {"say": "The stack trace tells you where it died. Not why.", "hl": "Not why.",
                "pains": ["Stripped release builds", "Can't reproduce it", "Minidumps need experts"]},
    "cost": {"say": "So the same crash comes back, night after night.", "hl": "night after night."},
    "reveal": {"say": "Meet Roota. Crash forensics for C++.", "hl": "Roota."},
    "how": {"say": "Roota reads the crash dump, follows the bad value back, and packs the evidence.",
            "steps": ["Crash dump", "Forensics", "Evidence", "Your AI"]},
    "product": {"say": "So you see what crashed, the bad value, and where it was set.",
                "question": "Why did orders-api crash at 3:07 AM?",
                "answer": "init() returns early when DB_URL is empty, so db is never set.",
                "evidence": [{"k": "Crash type", "v": "null pointer read"}, {"k": "Bad value", "v": "config->db == nullptr"},
                             {"k": "Set in", "v": "Config::init() config.cpp:88"}],
                "crashes": [{"title": "Null read in ConnectionPool::acquire()", "sig": "SIGSEGV", "svc": "orders-api", "n": "142"},
                            {"title": "Use-after-free in Session::close()", "sig": "SIGSEGV", "svc": "gateway", "n": "31"},
                            {"title": "Abort in Ledger::commit()", "sig": "SIGABRT", "svc": "ledger", "n": "4"}],
                "code": ["Pool& pool = config->db->pool();", "auto conn = pool.acquire();", "conn->exec(query);"],
                "fix": ["if (url.empty())", "  throw ConfigError(\"DB_URL\");"]},
    "features": {"say": "On your servers. With your own AI. Your code never leaves.", "items": ["Your servers", "Your AI", "Proven fixes", "No AI markup"]},
    "vision": {"say": "Whatever you ship in C++, know why it crashed.", "hl": "why"},
}


def _seed(post: dict) -> int:
    return int(hashlib.md5((post.get("title") or "roota").encode()).hexdigest()[:8], 16)


def _script(post: dict) -> dict:
    v = post.get("visual") or {}
    s = json.loads(json.dumps(DEFAULT_SCRIPT))
    for k, val in v.items():
        if isinstance(val, dict) and isinstance(s.get(k), dict):
            s[k].update({kk: vv for kk, vv in val.items() if vv not in (None, "", [])})
        elif val not in (None, "", []):
            s[k] = val
    brand = load_brand()
    s["cta"] = {"say": f"{brand.get('cta') or 'Join the waitlist'} at {brand.get('website', 'tryroota.dev')}."}
    return s


def _hl_words(say: str, hl: str | list | None) -> set[int]:
    """Indexes of the words to highlight (accent italic)."""
    words = [re.sub(r"[^\w+']", "", w).lower() for w in say.split()]
    targets = hl if isinstance(hl, list) else [hl] if hl else []
    out: set[int] = set()
    for t in targets:
        tw = [re.sub(r"[^\w+']", "", x).lower() for x in str(t).split() if x.strip()]
        for i in range(len(words) - len(tw) + 1):
            if tw and words[i:i + len(tw)] == tw:
                out.update(range(i, i + len(tw)))
    return out


def _chunks(words: list[dict], max_words: int) -> list[list[dict]]:
    """Group words into on-screen lines that replace each other: split at sentence/clause ends first,
    then split long clauses into balanced halves (no orphaned one- or two-word lines)."""
    clauses, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?;:]$", w["w"]) or (re.search(r",$", w["w"]) and len(cur) >= 3):
            clauses.append(cur)
            cur = []
    if cur:
        clauses.append(cur)
    merged: list[list[dict]] = []
    for c in clauses:                                   # glue tiny clauses to a neighbour when it still fits
        if merged and (len(c) <= 2 or len(merged[-1]) <= 2) and len(merged[-1]) + len(c) <= max_words + 1:
            merged[-1] = merged[-1] + c
        else:
            merged.append(c)
    out = []
    for c in merged:
        if len(c) <= max_words + 1:
            out.append(c)
            continue
        n = -(-len(c) // max_words)                     # number of parts, then balance them
        size = -(-len(c) // n)
        out += [c[k:k + size] for k in range(0, len(c), size)]
    return out


def plan(post: dict, folder: Path, theme: str | None = None) -> dict:
    """Pick scenes, synthesize the voice, time everything. Cached in folder/plan.json + voice.wav."""
    from . import voice as V
    folder = Path(folder)
    cache = folder / "plan.json"
    if cache.exists() and (folder / "voice.wav").exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    rng = random.Random(_seed(post))
    s = _script(post)
    theme = theme or (post.get("visual") or {}).get("theme") or rng.choice(["light", "dark"])

    from .screens import shots, pick as pick_screen
    try:
        real = shots()                                   # the real product screens from Figma (assets/screens)
    except Exception as e:                               # never let a screen problem stop the film
        print("  screens skipped:", e)
        real = []
    nightguard = post.get("pillar") == "proven-fixes" or (post.get("visual") or {}).get("pipeline") == "nightguard"
    screen_topics = {"product": ["product"] + (["nightguard"] if nightguard else []),
                     "features": ["servers", "privacy", "ai", "cost"]}

    used: set[str] = set()
    used_screens: set[str] = set()
    picks = []
    for slot, opts in SLOTS:
        o = opts[:]
        cands = [e for e in real if e["file"] not in used_screens and set(e["topics"]) & set(screen_topics.get(slot, []))]
        if cands:
            o += ["screen", "screen"]                    # real screens are preferred when one fits the beat
        rng.shuffle(o)
        if theme == "light":
            o = [x for x in o if x != "glitch"] or ["kinetic"]
        typ = next((x for x in o if x not in used or x in ("kinetic", "screen")), o[0])
        if cands and rng.random() < 0.7:                 # show the real product screens most of the time
            typ = "screen"
        if slot == "reveal" and rng.random() < 0.5 and "logo_reveal" in opts:
            typ = "logo_reveal"
        scr = None
        if typ == "screen":
            info = s.get(slot) or {}
            scr = pick_screen(cands, " ".join([info.get("say", "")] + list(info.get("items") or [])), rng, allow_roadmap=True)
            used_screens.add(scr["file"])
        elif typ != "kinetic":
            used.add(typ)
        picks.append((slot, typ, scr))

    flips = set(rng.sample([i for i, (sl, ty, _) in enumerate(picks) if sl not in ("reveal", "cta") and ty != "screen"],
                           k=rng.choice([1, 2])))
    clips, beats, t = [], [], 0.25
    for i, (slot, typ, scr) in enumerate(picks):
        info = s.get(slot) or {}
        say_text = info.get("say") or ""
        audio, wts = V.say(say_text) if say_text else (None, [])
        vdur = (len(audio) / V.SR) if audio is not None else 0.0
        dur = max(LEAD + vdur + TAIL, MIN_DUR.get(typ, 3.0))
        hl = _hl_words(say_text, info.get("hl"))
        words = [{"w": w, "t": round(t + LEAD + wt, 3), "hl": j in hl} for j, (w, wt) in enumerate(wts)]
        full = typ in ("kinetic", "glitch")
        beats.append({
            "slot": slot, "type": typ, "s": round(t, 3), "d": round(dur, 3), "inv": i in flips,
            "variant": rng.randint(0, 99), "trans": rng.choice(["blur", "whip", "zoom", "iris", "blur", "rise"]),
            "chunks": _chunks(words, 7 if full else 6), "say": say_text,
            "data": {**{k: v for k, v in info.items() if k not in ("say", "hl")}, **({"screen": scr} if scr else {})},
        })
        if audio is not None:
            clips.append((t + LEAD, audio))
        t += dur
    beats.append({"slot": "outro", "type": "outro", "s": round(t, 3), "d": OUTRO, "inv": False,
                  "variant": rng.randint(0, 99), "trans": "blur", "chunks": [], "say": "", "data": {}})
    total = round(t + OUTRO, 2)
    icons = ICONS[:]
    rng.shuffle(icons)
    spec = {"theme": theme, "total": total, "beats": beats, "icons": icons, "seed": _seed(post),
            "service": s.get("service"), "signal": s.get("signal"), "crash_fn": s.get("crash_fn"),
            "product": s.get("product"), "features": s.get("features"), "problem": s.get("problem"),
            "how": s.get("how")}
    V.write_track(clips, total, folder / "voice.wav")
    cache.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    return spec


def render_narrated(post: dict, folder: Path, aspect: str = "9:16", preview=None, motion_blur: bool = True,
                    out_name: str | None = None) -> Path:
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    spec = plan(post, folder)
    Wd, Hd = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    out = folder / (out_name or ("video_16x9.mp4" if aspect == "16:9" else "video.mp4"))
    return _record("explainer/narrated.html.j2", {"spec_json": json.dumps(spec).replace("</", "<\\/")}, Wd, Hd,
                   out, preview, motion_blur, (post.get("title") or "roota") + aspect, fmt="explainer",
                   voice=folder / "voice.wav")


def cover_time(spec: dict) -> float:
    b = next((b for b in spec["beats"] if b["slot"] == "reveal"), spec["beats"][0])
    return round(b["s"] + min(b["d"] - 0.4, 2.4), 2)


def render_all(post: dict, folder: Path) -> list[Path]:
    folder = Path(folder).resolve()
    render_narrated(post, folder, "9:16")
    render_narrated(post, folder, "16:9")
    spec = plan(post, folder)
    at = cover_time(spec)
    shots = render_narrated(post, folder, "9:16", preview=[at], out_name="cover.mp4")
    (Path(shots) / f"cover_t{at:05.2f}.jpg").replace(folder / "image.jpg")
    return [folder / "image.jpg"]
