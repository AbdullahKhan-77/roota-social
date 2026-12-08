"""Real Roota product screens for the explainer films.

The HTML screens in assets/screens/ (exported from the Figma file) are rendered once to crisp images,
and the positions of the parts to zoom into / click are measured from the page itself.
Results are cached in .cache/screens/ and rebuilt when a screen file changes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from .render import ROOT

DIR = ROOT / "assets" / "screens"
CACHE = ROOT / ".cache" / "screens"
SCALE = 1.5          # 2880x1620 images: sharp even when the film zooms in 2x


def catalogue() -> list[dict]:
    p = DIR / "screens.yaml"
    if not p.exists():
        return []
    items = (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("screens") or []
    out = []
    for s in items:
        if s.get("image"):                                # PNG/JPG export, found by its number prefix
            hits = sorted(f for f in (DIR / "images").glob(f"{s['image']}*") if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
            if hits:
                out.append({**s, "file": "images/" + hits[0].name})
        elif s.get("file") and (DIR / s["file"]).exists():
            out.append(s)
    return out


def _key(s: dict) -> str:
    h = hashlib.md5()
    for f in (DIR / s["file"], DIR / "screens.css", DIR / "fonts.css"):
        if f.exists():
            h.update(f.read_bytes())
    h.update(json.dumps(s, sort_keys=True).encode())
    return h.hexdigest()[:10]


def shots() -> list[dict]:
    """Render every catalogued screen (cached). Returns entries with image path and measured rects."""
    items = catalogue()
    if not items:
        return []
    CACHE.mkdir(parents=True, exist_ok=True)
    out, todo = [], []
    for s in [i for i in items if i.get("image")]:       # exported images: just scale to 2880x1620
        stem = f"img-{s['image']}"
        meta = CACHE / f"{stem}.json"
        if meta.exists() and json.loads(meta.read_text(encoding="utf-8")).get("key") == _key(s):
            out.append(json.loads(meta.read_text(encoding="utf-8")))
            continue
        from PIL import Image
        im = Image.open(DIR / s["file"]).convert("RGB")
        im = im.resize((int(1920 * SCALE), int(1080 * SCALE)), Image.LANCZOS)
        img = CACHE / f"{stem}.jpg"
        im.save(img, quality=90)
        entry = {"key": _key(s), "file": s["file"], "img": "/" + img.relative_to(ROOT).as_posix(), "w": 1920, "h": 1080,
                 "topics": s.get("topics") or [], "roadmap": bool(s.get("roadmap")),
                 "focus": [f for f in (s.get("focus") or []) if isinstance(f, list)] or [[264, 84, 1656, 996]],
                 "click": s.get("click") if isinstance(s.get("click"), list) else None}
        meta.write_text(json.dumps(entry), encoding="utf-8")
        out.append(entry)
    items = [i for i in items if not i.get("image")]
    for s in items:
        stem = Path(s["file"]).stem
        meta = CACHE / f"{stem}.json"
        if meta.exists() and json.loads(meta.read_text(encoding="utf-8")).get("key") == _key(s):
            out.append(json.loads(meta.read_text(encoding="utf-8")))
        else:
            todo.append(s)
    if todo:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=SCALE)
            for s in todo:
                stem = Path(s["file"]).stem
                page.goto((DIR / s["file"]).as_uri())
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(150)
                img = CACHE / f"{stem}.jpg"
                page.screenshot(path=str(img), type="jpeg", quality=90)
                rect = ("sel => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect();"
                        " return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; }")
                focus = [r for r in ((sel if isinstance(sel, list) else page.evaluate(rect, sel)) for sel in s.get("focus") or [])
                         if r and r[2] > 0]
                click = page.evaluate(rect, s["click"]) if s.get("click") else None
                entry = {"key": _key(s), "file": s["file"], "img": "/" + img.relative_to(ROOT).as_posix(),
                         "w": 1920, "h": 1080, "topics": s.get("topics") or [], "roadmap": bool(s.get("roadmap")),
                         "focus": focus or [[264, 84, 1656, 996]],
                         "click": [click[0] + click[2] / 2, click[1] + click[3] / 2] if click else None}
                (CACHE / f"{stem}.json").write_text(json.dumps(entry), encoding="utf-8")
                out.append(entry)
            browser.close()
    return out


TOPIC_WORDS = {"servers": ["server", "on-prem", "self-host", "air-gap", "network", "leave", "stays"],
               "privacy": ["privacy", "private", "scrub", "leave", "stays", "secret", "code never"],
               "ai": ["your ai", "own ai", "model", "markup", "token"], "cost": ["markup", "cost", "price", "token", "bill"],
               "nightguard": ["night guard", "rollback", "roll back", "overnight", "while you sleep", "verified", "pr"]}


def pick(entries: list[dict], text: str, rng, allow_roadmap: bool) -> dict | None:
    """Choose the screen that best matches what the narrator says in this beat."""
    pool = [e for e in entries if allow_roadmap or not e["roadmap"]]
    if not pool:
        return None
    t = (text or "").lower()
    scored = [(sum(w in t for top in e["topics"] for w in TOPIC_WORDS.get(top, [])), rng.random(), e) for e in pool]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return scored[0][2]
