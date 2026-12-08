"""Visual variety for image posts: every post gets a "look" (theme, headline type, layout, background
pattern, header style, evidence card), chosen so it differs from the last few posts.

themes   dark (site look) · light (cream paper) · green (Roota green, ink text)
type     display (condensed caps) · editorial (sentence case, serif italic accent)
layout   center · top · bottom
deco     none · grid · dots · glow · mark (big outline logo) · rings
header   classic (logo + label) · chip (label in a pill) · handle (@tryroota)
object   alert (on-call card) · terminal · commit · chat (team message)
"""
from __future__ import annotations

import json
import random

THEMES = ["dark", "light", "green"]
TYPES = ["display", "editorial"]
LAYOUTS = ["center", "top", "bottom"]
DECOS = ["none", "grid", "dots", "glow", "mark", "rings"]
HEADERS = ["classic", "chip", "handle"]
OBJECTS = ["alert", "terminal", "commit", "chat"]
WEIGHTS = {"dark": 4, "light": 3, "green": 2}          # dark stays the home look, but never twice in a row


def _recent_looks(n: int = 6) -> list[dict]:
    from .generate import PUBLISHED, QUEUE
    out = []
    for p in sorted([*QUEUE.glob("*/post.json"), *PUBLISHED.glob("*/post.json")], key=lambda p: p.parent.name, reverse=True)[:n]:
        try:
            lk = json.loads(p.read_text(encoding="utf-8")).get("look")
            if lk:
                out.append(lk)
        except Exception:
            pass
    return out


def pick_look(post: dict, recent: list[dict] | None = None, rng: random.Random | None = None) -> dict:
    rng = rng or random.Random()
    recent = _recent_looks() if recent is None else recent
    last = recent[0] if recent else {}
    themes = [t for t in THEMES if t != last.get("theme")]
    theme = rng.choices(themes, weights=[WEIGHTS[t] for t in themes])[0]
    for _ in range(40):
        look = {"theme": theme, "type": rng.choice(TYPES), "layout": rng.choice(LAYOUTS),
                "deco": rng.choice(DECOS), "header": rng.choice(HEADERS), "object": rng.choice(OBJECTS)}
        if post.get("format") == "crash_fix":
            look["layout"] = "top"                      # the trace + evidence card needs the room
        sig = lambda l: (l.get("type"), l.get("layout"), l.get("deco"))
        if sig(look) not in {sig(r) for r in recent[:4]} and look["deco"] != last.get("deco") \
                and look["object"] != last.get("object"):
            return look
    return look
