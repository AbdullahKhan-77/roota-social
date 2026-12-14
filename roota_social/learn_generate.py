"""Writes lesson scripts, keeps the review queue, renders approved lessons and opens the daily lesson issue.

Daily flow (python -m roota_social lessons tick):
  1. keep 3 lessons in the pipeline: draft new scripts (AI writes, a strict reviewer pass fixes errors)
     review on  -> each draft opens an issue "Review lesson: ..."; reply /approve or /redo
     review off -> drafts are approved immediately
  2. render approved drafts (9:16 + 16:9 + cover) -> lessons/ready/
  3. Mon-Fri: move the oldest ready lesson to lessons/published/ and open "Today's lesson: ..." with captions + files
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import shutil
from pathlib import Path

import requests
import yaml

from .learn import DRAFTS, PUBLISHED, READY, channel, render_all, slug
from .llm import complete_json
from .render import ROOT

TOPICS = ROOT / "content" / "learn" / "topics.yaml"
STATE = ROOT / "content" / "learn" / "state.json"
CATS = ["dsa", "systems", "cpp", "ai", "fundamentals"]
SCENES = {"title", "kinetic", "definition", "steps", "code", "compare", "flow", "array", "tree", "stack", "memory",
          "bigo", "quiz", "recap"}
VISUAL = SCENES - {"title", "kinetic", "recap", "quiz", "definition"}

SYSTEM = """You write short faceless tech lessons for the channel "{name}" ({tagline}).
Audience: CS students and junior engineers. A calm male narrator reads your script; words appear on screen as he
speaks, between animated teaching visuals. Being CORRECT matters more than being clever: every claim, number and
line of code must be right. Teach one idea well. Plain spoken English, short sentences, no hype, no emojis."""

PROMPT = """Write a 90-120 second lesson on: {topic}
Category: {cat}

Return JSON:
{{
 "title": "short lesson title (max 40 chars)",
 "beats": [ 10-13 beats, in order. Each beat: {{"type": one of the scene types below, "say": "what the narrator says, max 28 words", ...that type's data}} ],
 "linkedin_text": "3-6 short lines teaching the core idea, then 'Full 2-minute lesson in the video.' No hashtags.",
 "instagram_caption": "1-2 short lines. No hashtags.",
 "x_text": "one or two sentences, max 200 chars, no hashtags, no links",
 "hashtags": [5 relevant hashtags without #, most specific first]
}}

Scene types and their data (copy key names exactly):
- title:      {{"kicker": "Category · subtopic", "title": "max 36 chars"}}            FIRST beat, always
- kinetic:    {{"hl": "1-3 words copied from say"}}                                   words only, for a punchy line
- definition: {{"term": "max 24 chars", "definition": "max 110 chars, precise"}}
- steps:      {{"steps": [2-4 items, max 36 chars each]}}
- code:       {{"lang": "cpp|python|java|js|go", "code": [3-12 lines, max 44 chars each, must be correct and compile],
               "focus": [1-based line numbers explained, in order, max 4], "notes": {{"line number": "max 22 chars"}}}}
- compare:    {{"left": {{"label": "max 18 chars", "items": [2-3, max 34 chars]}}, "right": {{...same}}}}  left = wrong/old, right = right/new
- flow:       {{"nodes": [3-5 labels, max 16 chars]}}                                 a pipeline, request path or architecture
- array:      {{"values": [5-9 short values], "ops": [3-8 steps, in the order the narrator describes them]}}
               op shapes: {{"op":"pointer","name":"i","at":0}} {{"op":"move","name":"i","to":3}} {{"op":"highlight","at":[2],"tone":"focus|good|bad"}}
                          {{"op":"dim","at":[0,1]}} {{"op":"swap","a":1,"b":4}} {{"op":"set","at":2,"value":"9"}}  any op may add "text": "max 24 chars"
               indices must be valid; the ops must match the narration exactly
- tree:       {{"nodes": [level-order values, null for empty, max 15], "path": [indices visited in order], "found": index or null}}  must be a valid BST if you call it one
- stack:      {{"kind": "stack|queue", "ops": [{{"push": "x"}}, {{"pop": true}} ...] max 8}}
- memory:     {{"stack": [{{"name","value","points_to": heap id or null, "dangling": true|false}}] max 2, "heap": [{{"id","label","value","freed": true|false}}] max 2}}
- bigo:       {{"curves": subset of ["1","log n","n","n log n","n^2","2^n"], "highlight": one of them}}
- quiz:       {{"question": "max 70 chars", "options": [3 short options], "answer": index}}   at most one, near the end; the say asks the question
- recap:      {{"points": [3 items, max 32 chars]}}                                    LAST beat, always

Rules:
- Total narration 230-300 words. Hook in the first two beats (why should anyone care?).
- At least 3 visual beats from: steps, code, compare, flow, array, tree, stack, memory, bigo.
- Say lines are spoken: no code symbols, write "O of n" style math as "O(n)" (the voice reads it), say "C plus plus" as "C++".
- The visuals must match what the narrator says at that moment.
- No invented statistics. If unsure about a detail, leave it out.
{roota}
Do not end with a call to follow; the video adds its own end card.
"""

REVIEW = """You are a strict senior engineer reviewing a lesson script before it is published to thousands of students.
Check EVERY technical claim, complexity, definition and line of code (does it compile, is the algorithm right,
do array ops / tree paths match the narration and use valid indices). Fix anything wrong or misleading, keep the
same JSON shape and scene types, keep it 230-300 spoken words, and return the corrected JSON only.

Lesson JSON:
{lesson}"""


def _state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"done": [], "cat": 0, "theme": 0, "n": 0}


def _save_state(s: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, indent=1), encoding="utf-8")


def next_topic(state: dict, override: str | None = None) -> tuple[str, str]:
    if override:
        return override, "custom"
    bank = yaml.safe_load(TOPICS.read_text(encoding="utf-8")) or {}
    for k in range(len(CATS)):
        cat = CATS[(state.get("cat", 0) + k) % len(CATS)]
        left = [t for t in bank.get(cat) or [] if t not in state.get("done", [])]
        if left:
            state["cat"] = (CATS.index(cat) + 1) % len(CATS)
            return random.choice(left[:4]), cat
    state["done"] = []                                   # everything taught: start over with fresh angles
    return next_topic(state)


def validate(lesson: dict) -> None:
    beats = lesson.get("beats") or []
    if not (8 <= len(beats) <= 15):
        raise ValueError(f"need 10-13 beats, got {len(beats)}")
    if beats[0].get("type") != "title":
        beats.insert(0, {"type": "title", "say": lesson.get("title", ""), "kicker": "Lesson", "title": lesson.get("title", "")})
    words = 0
    for i, b in enumerate(beats):
        t = b.get("type")
        if t not in SCENES:
            raise ValueError(f"beat {i}: unknown type {t}")
        say = re.sub(r"[`*_#]", "", str(b.get("say", ""))).strip()
        if not say:
            raise ValueError(f"beat {i}: empty say")
        if len(say.split()) > 34:
            raise ValueError(f"beat {i}: say is {len(say.split())} words, max 28")
        b["say"] = say
        words += len(say.split())
        if t == "code":
            code = b.get("code") or []
            if not code or len(code) > 12:
                raise ValueError(f"beat {i}: code needs 1-12 lines")
            b["code"] = [str(c)[:52] for c in code]
            b["focus"] = [int(x) for x in (b.get("focus") or []) if str(x).isdigit() and 1 <= int(x) <= len(code)][:4]
            b["notes"] = {str(k): str(v)[:26] for k, v in (b.get("notes") or {}).items()}
        if t == "array":
            n = len(b.get("values") or [])
            if not (3 <= n <= 10):
                raise ValueError(f"beat {i}: array needs 3-10 values")
            for o in b.get("ops") or []:
                for key in ("at", "to", "a", "b"):
                    for v in ([o[key]] if not isinstance(o.get(key), list) else o[key]) if key in o else []:
                        if not isinstance(v, int) or not 0 <= v < n:
                            raise ValueError(f"beat {i}: array op index {v} out of range")
        if t == "tree":
            nodes = b.get("nodes") or []
            if len(nodes) > 15 or any(not isinstance(p, int) or p >= len(nodes) or nodes[p] is None for p in b.get("path") or []):
                raise ValueError(f"beat {i}: tree path must point at existing nodes")
        if t == "quiz":
            if len(b.get("options") or []) < 2 or not isinstance(b.get("answer"), int) or b["answer"] >= len(b["options"]):
                raise ValueError(f"beat {i}: quiz needs options and a valid answer index")
    if beats[-1].get("type") != "recap":
        raise ValueError("last beat must be a recap")
    if not 180 <= words <= 340:
        raise ValueError(f"narration is {words} words; aim for 230-300")
    if sum(b["type"] in VISUAL for b in beats) < 3:
        raise ValueError("needs at least 3 visual beats")


def draft(topic: str | None = None) -> Path:
    """Write one lesson script into lessons/drafts/. Returns its folder."""
    ch, state = channel(), _state()
    topic, cat = next_topic(state, topic)
    roota = ""
    if random.random() < float(ch.get("roota_mentions") or 0) and cat in ("cpp", "systems"):
        roota = ("- Optional, only if it fits naturally: one short line saying tools like Roota (tryroota.dev, coming soon) "
                 "trace a crash back to its root cause. No other promotion.")
    system = SYSTEM.format(name=ch.get("name", ""), tagline=ch.get("tagline", ""))
    prompt = PROMPT.format(topic=topic, cat=cat, roota=roota)
    last = None
    for attempt in range(4):
        try:
            lesson = complete_json(system, prompt)
            lesson = complete_json(system, REVIEW.format(lesson=json.dumps(lesson, ensure_ascii=False)))
            validate(lesson)
            break
        except Exception as e:                           # retry with the reason
            last = e
            prompt += f"\n\nYour previous answer was rejected: {e}. Fix it and follow the schema exactly."
    else:
        raise RuntimeError(f"could not write a valid lesson on {topic!r}: {last}")
    state["theme"] = state.get("theme", 0) + 1
    lesson.update({"topic": topic, "category": cat, "theme": ["dark", "light"][state["theme"] % 2] if cat != "cpp" else "dark",
                   "approved": not ch.get("review", True), "created": dt.datetime.utcnow().isoformat(timespec="seconds")})
    state.setdefault("done", []).append(topic)
    _save_state(state)
    folder = DRAFTS / f"{dt.datetime.utcnow():%Y-%m-%d-%H%M%S}-{slug(lesson['title'])}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lesson.json").write_text(json.dumps(lesson, indent=1, ensure_ascii=False), encoding="utf-8")
    (folder / "SCRIPT.md").write_text(script_md(lesson), encoding="utf-8")
    if not lesson["approved"]:
        url, num = open_issue(f"Review lesson: {lesson['title']}", review_body(lesson, folder), ["lesson-review"])
        if num:
            lesson["issue"] = num
            (folder / "lesson.json").write_text(json.dumps(lesson, indent=1, ensure_ascii=False), encoding="utf-8")
    return folder


def script_md(lesson: dict) -> str:
    lines = [f"# {lesson['title']}", f"*{lesson.get('category')} · {lesson.get('topic')}*", ""]
    for i, b in enumerate(lesson["beats"], 1):
        extra = {k: v for k, v in b.items() if k not in ("type", "say", "hl")}
        lines.append(f"**{i}. {b['type']}**: {b['say']}")
        if b["type"] == "code":
            lines.append("```" + str(b.get("lang", "")) + "\n" + "\n".join(b.get("code") or []) + "\n```")
        elif extra:
            lines.append(f"<sub>{json.dumps(extra, ensure_ascii=False)[:300]}</sub>")
        lines.append("")
    return "\n".join(lines)


def review_body(lesson: dict, folder: Path) -> str:
    words = sum(len(b["say"].split()) for b in lesson["beats"])
    rel = folder.relative_to(ROOT).as_posix()
    repo, branch = os.getenv("GITHUB_REPOSITORY", ""), os.getenv("GITHUB_REF_NAME") or "main"
    return f"""**New lesson script** ({len(lesson['beats'])} scenes, {words} spoken words, about {round(words / 2.5)} s).

Reply with one of these:
- `/approve` renders it (about 45 min) and queues it for the next weekday
- `/redo` throws it away and writes a new script on another topic
- or [edit the script](https://github.com/{repo}/edit/{branch}/{rel}/lesson.json) first, then reply `/approve`

---
{script_md(lesson)}"""


def open_issue(title: str, body: str, labels: list[str]) -> tuple[str | None, int | None]:
    repo, token = os.getenv("GITHUB_REPOSITORY"), os.getenv("ISSUE_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not (repo and token):
        print("  (no GitHub token here: skipped issue)", title)
        return None, None
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    for lb in labels:
        requests.post(f"https://api.github.com/repos/{repo}/labels", headers=h, timeout=30,
                      json={"name": lb, "color": "5B8CFF"})
    r = requests.post(f"https://api.github.com/repos/{repo}/issues", headers=h, timeout=30,
                      json={"title": title[:250], "body": body[:65000], "labels": labels})
    if r.status_code >= 300:
        print("  issue failed", r.status_code, r.text[:200])
        return None, None
    return r.json()["html_url"], r.json()["number"]


def comment_close(num: int, text: str) -> None:
    repo, token = os.getenv("GITHUB_REPOSITORY"), os.getenv("ISSUE_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not (repo and token and num):
        return
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    requests.post(f"https://api.github.com/repos/{repo}/issues/{num}/comments", headers=h, json={"body": text}, timeout=30)
    requests.patch(f"https://api.github.com/repos/{repo}/issues/{num}", headers=h, json={"state": "closed"}, timeout=30)


def _drafts() -> list[tuple[Path, dict]]:
    out = []
    for f in sorted(DRAFTS.glob("*/lesson.json")):
        out.append((f.parent, json.loads(f.read_text(encoding="utf-8"))))
    return out


def render_approved(limit: int = 2) -> list[Path]:
    done = []
    for folder, lesson in _drafts():
        if not lesson.get("approved") or len(done) >= limit:
            continue
        print("Rendering lesson:", lesson["title"])
        render_all(lesson, folder)
        dest = READY / folder.name
        shutil.move(str(folder), dest)
        done.append(dest)
    return done


def review(issue: int, action: str) -> Path | None:
    """Handle /approve or /redo on a review issue."""
    for folder, lesson in _drafts():
        if lesson.get("issue") != issue:
            continue
        if action == "redo":
            shutil.rmtree(folder)
            comment_close(issue, "Thrown away. Writing a new script on another topic…")
            return draft()
        lesson["approved"] = True
        (folder / "lesson.json").write_text(json.dumps(lesson, indent=1, ensure_ascii=False), encoding="utf-8")
        comment_close(issue, "Approved. Rendering now; it will go out on the next weekday.")
        return folder
    print("No draft found for issue", issue)
    return None


def publish_today() -> Path | None:
    if dt.datetime.utcnow().weekday() >= 5 and not os.getenv("FORCE_PUBLISH"):
        print("Weekend: no lesson today")
        return None
    ready = sorted(p for p in READY.iterdir() if p.is_dir()) if READY.exists() else []
    if not ready:
        print("No rendered lesson ready")
        return None
    folder = ready[0]
    lesson = json.loads((folder / "lesson.json").read_text(encoding="utf-8"))
    dest = PUBLISHED / folder.name
    shutil.move(str(folder), dest)
    repo, branch = os.getenv("GITHUB_REPOSITORY", ""), os.getenv("GITHUB_REF_NAME") or "main"
    rel = dest.relative_to(ROOT).as_posix()
    link = lambda f: f"[{f}](https://github.com/{repo}/raw/{branch}/{rel}/{f})"
    tags = " ".join("#" + t.lstrip("#") for t in (lesson.get("hashtags") or [])[:5])
    ch = channel()
    body = f"""**Today's lesson: {lesson['title']}**. Post it, then close this issue.

## LinkedIn (16:9 video: {link('video_16x9.mp4')})
```
{lesson.get('linkedin_text', '').strip()}

Follow {ch.get('handle', '')} for a new lesson every weekday.

{tags}
```
## Instagram Reels / TikTok / YouTube Shorts (9:16 video: {link('video.mp4')})
```
{lesson.get('instagram_caption', '').strip()}

{tags}
```
## X (16:9 video: {link('video_16x9.mp4')})
```
{(lesson.get('x_text') or '').strip()} {('#' + lesson['hashtags'][0].lstrip('#')) if lesson.get('hashtags') else ''}
```
Cover image: {link('image.jpg')}

<sub>Links work a few seconds after this issue opens (once the run has pushed).</sub>"""
    open_issue(f"Today's lesson: {lesson['title']}", body, ["todays-lesson"])
    return dest


def tick(pipeline: int = 3, topic: str | None = None) -> None:
    waiting = len(_drafts()) + (len([p for p in READY.iterdir() if p.is_dir()]) if READY.exists() else 0)
    for _ in range(min(2, max(0, pipeline - waiting))):
        try:
            print("Drafted:", draft(topic))
        except Exception as e:
            print("Draft failed:", e)
    render_approved()
    publish_today()
