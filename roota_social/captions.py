"""Captions that don't read like AI, and hashtags picked from a curated list (content/hashtags.yaml).

1. AI_TELLS: phrases and habits that make a caption look machine-written. Any hit = the draft is rewritten.
2. clean(): deterministic fixes (dashes, emojis, curly quotes, stray hashtags, spacing).
3. voice_examples(): the founder's own writing from content/voice_examples.md, used as style reference.
4. pick_hashtags(): per-platform tags from the bank, rotated per post; never invented by the AI.
"""
from __future__ import annotations

import hashlib
import re

import yaml

from .render import ROOT

AI_TELLS = [
    r"\bdelv(e|es|ing)\b", r"\bunlock", r"\bunleash", r"\belevat(e|es|ing)\b", r"game.?changer", r"revolution",
    r"\bseamless", r"\bleverag", r"\bharness", r"\blandscape\b", r"\brealm\b", r"\btapestry\b", r"\btestament\b",
    r"\bembark", r"in today'?s", r"fast.?paced", r"ever.?evolving", r"let'?s dive", r"\bdive (in|into)\b", r"deep dive",
    r"buckle up", r"here'?s the thing", r"it'?s not just .{1,40}, it'?s", r"imagine a world", r"picture this",
    r"say goodbye to", r"look no further", r"supercharg", r"\bempower", r"cutting.?edge", r"state.of.the.art",
    r"\brobust\b", r"\bstreamlin", r"transformative", r"\bpivotal\b", r"\bparamount\b", r"\bfurthermore\b",
    r"\bmoreover\b", r"in conclusion", r"whether you'?re", r"\bjourney\b", r"\bnavigat(e|ing) the\b",
    r"the best part\?", r"\bgame plan\b", r"\bnext level\b", r"\b10x\b", r"\bmagic\b", r"\bseamlessly\b",
    r"\bin the world of\b", r"\bat the end of the day\b", r"\bwhat if i told you\b", r"\bspoiler\b",
    r"🚀", r"✨", r"💡", r"🔥", r"👇", r"🎯", r"⚡",
]
_TELL_RE = re.compile("|".join(AI_TELLS), re.I)
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")


def ai_tells(text: str) -> list[str]:
    return sorted({m.group(0).lower() for m in _TELL_RE.finditer(text or "")})


def clean(text: str, keep_emoji: int = 0) -> str:
    """Remove the punctuation and formatting habits that give AI captions away."""
    t = (text or "").strip()
    t = t.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    t = re.sub(r"\s*[—–]\s*", ", ", t)                 # em/en dashes -> comma
    t = re.sub(r"(?m)^\s*[-*•]\s+", "", t)                         # bullet glyphs at line starts
    t = re.sub(r"(?<!\w)#\w+", "", t)                              # hashtags belong at the end, added by code
    emojis = _EMOJI_RE.findall(t)
    if len(emojis) > keep_emoji:
        t = _EMOJI_RE.sub("", t)
    t = re.sub(r"!{2,}", "!", t)
    t = re.sub(r"\.\.\.+", "...", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" +([,.!?;:])", r"\1", t)
    t = re.sub(r",\s*,", ",", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return "\n".join(line.strip() for line in t.split("\n")).strip()


def voice_examples(limit_chars: int = 3000) -> str:
    p = ROOT / "content" / "voice_examples.md"
    if not p.exists():
        return ""
    parts = p.read_text(encoding="utf-8").split("\n---")[1:]                        # skip the instructions block
    ex = ["\n".join(l for l in part.splitlines() if l.strip() and not l.lstrip().startswith("#")).strip() for part in parts]
    ex = [e for e in ex if len(e) > 40]
    return "\n\n---\n\n".join(ex)[:limit_chars]


def pick_hashtags(post: dict, pillar: str) -> dict[str, list[str]]:
    bank = yaml.safe_load((ROOT / "content" / "hashtags.yaml").read_text(encoding="utf-8"))
    n = bank.get("per_platform", {})
    seed = int(hashlib.md5((post.get("title") or "roota").encode()).hexdigest(), 16)

    def rot(lst: list[str], k: int) -> list[str]:
        if not lst:
            return []
        o = seed % len(lst)
        return (lst[o:] + lst[:o])[:k]

    core, pil, brand = bank.get("core", []), bank.get("pillars", {}).get(pillar, []), bank.get("brand", [])
    ig_n, li_n = min(5, int(n.get("instagram", 5))), int(n.get("linkedin", 3))
    instagram = (brand[:1] + rot(core, 2) + rot(pil, ig_n))[:ig_n]
    linkedin = (rot(core, 1) + rot(pil, li_n))[:li_n]
    xt = bank.get("x_by_pillar", {}).get(pillar) or (core[0] if core else None)
    x = [xt][: int(n.get("x", 1))] if xt else []

    def dedupe(lst):
        seen, out = set(), []
        for h in lst:
            if h.lower() not in seen:
                seen.add(h.lower())
                out.append(h)
        return out
    return {"instagram": dedupe(instagram), "linkedin": dedupe(linkedin), "x": dedupe(x)}


def with_x_tags(text: str, tags: list[str]) -> str:
    tail = " ".join("#" + t for t in tags)
    return text if not tags or len(text) + len(tail) + 2 > 280 else f"{text}\n\n{tail}"


# ---------------------------------------------------------------- pre-launch call to action
# Roota isn't live yet, so every caption ends with the waitlist line, added here by code (never by the AI).
_OLD_CTA = re.compile(r"(?i)[^.!?\n]*(tryroota\.dev|link in bio|start(ing)? (for )?free|sign ?up|waitlist|join us at)[^.!?\n]*[.!?]?")


def waitlist_line(platform: str, link: bool = True) -> str:
    try:
        site = (yaml.safe_load((ROOT / "brand.yaml").read_text(encoding="utf-8")) or {}).get("website", "tryroota.dev")
    except Exception:
        site = "tryroota.dev"
    if platform == "instagram" or not link:
        return "Join the waitlist, link in bio."
    return f"Join the waitlist: {site}"


def with_cta(text: str, platform: str, link: bool = True) -> str:
    """Remove any CTA line the AI wrote, then end with the waitlist line. Safe to run twice."""
    body = re.sub(r"\n{3,}", "\n\n", re.sub(r"(?m)[ \t]+$", "", _OLD_CTA.sub("", (text or "").strip()))).strip()
    line = waitlist_line(platform, link)
    if platform == "x":
        sep = " " if len(body) + len(line) + 1 <= 230 else ""
        return f"{body} {line}".strip() if sep else body[: 229 - len(line)].rstrip(" ,.") + ". " + line
    return f"{body}\n\n{line}"
