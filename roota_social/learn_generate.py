"""Writes lesson scripts, keeps the review queue, renders approved lessons and opens the daily lesson issue.

Daily flow (python -m roota_social lessons tick):
  1. keep 3 lessons in the pipeline: draft new scripts (AI writes, a strict reviewer pass fixes errors)
     review on  -> each draft opens an issue "Review lesson: ..."; reply /approve or /redo
     review off -> drafts are approved immediately
  2. render approved drafts (Instagram 9:16 video + cover) -> lessons/ready/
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
CREATE = {"title", "tree", "array", "bars", "table", "code", "formula", "counter", "graph", "flow", "memory", "grid",
          "stack", "term", "card", "icons", "plot"}
CHANGE = {"clear", "move", "focus", "unfocus", "stamp", "note", "visit", "reset", "badge", "ghost", "mark", "dim", "set",
          "text", "swap", "ptr", "range", "add", "push", "pop", "line", "lines", "edge", "packet", "link", "free", "draw", "circle"}
VISUAL = CREATE - {"title", "formula", "counter", "card"}

SYSTEM = """You write short faceless tech lessons for the Instagram channel "{name}" ({tagline}).
The style is a STORY told over ONE evolving picture, like the best educational reels: a concrete example with
names and real values, a problem, the obvious approach, the trick, why it works, then the code.
A calm male narrator reads your lines; small subtitles show them at the bottom. In the middle, a few objects
(an array, a tree, a table, code ...) are created once and then CHANGED step by step as he speaks
(pointers move, cells light up, rows get added, counters tick). The picture must always show exactly what is being said.
Being CORRECT matters more than anything: every claim, number, index and line of code must be right.
Plain spoken English, short sentences, curious tone, no hype, no emojis."""

PROMPT = """Write a 100-140 second story lesson on: {topic}
Category: {cat}

Return JSON:
{{
 "title": "short lesson title (max 50 chars)",
 "kicker": "2-3 word series label, e.g. Interview classic, C++ crashes, How it works",
 "beats": [ 16-26 beats in order ],
 "instagram_caption": "1-2 short lines that make people want to watch. No hashtags.",
 "linkedin_text": "3-6 short lines teaching the core idea. No hashtags.",
 "x_text": "one or two sentences, max 200 chars, no hashtags, no links",
 "hashtags": [5 relevant hashtags without #, most specific first]
}}

A beat: {{"chapter": "optional, starts a new chapter, 1-3 words (The problem / The obvious way / The trick / Why it works / The code)",
          "say": "ONE short spoken sentence, 4-18 words",
          "keys": ["1-3 words from say to colour in the subtitle"],
          "do": [ ops that happen while it is spoken ]}}
Each op may carry "when": "a word from that beat's say" (the op lands on that word). Give "when" to almost every op.
Max 3 objects on screen at once; the screen stacks them top to bottom in this order: place "upper" (formula, counter), "main", "lower".

OBJECTS (create once with an id, then change them):
- title    {{"op":"title","id":"hook","text":"max 4 words","kicker":"optional","sub":"optional short line","keys":["word"]}}   only for the hook
- array    {{"op":"array","id":"a","values":[3,9,11,6,2,8],"label":"optional"}}            3-9 values
- bars     {{"op":"bars","id":"b","values":[5,2,8,1]}}                                     numbers as bars (sorting)
- tree     {{"op":"tree","id":"t","nodes":["Rose","Ann","Ben","Cal",null,"Eve"]}}          level order, null = gap, max 15; names or numbers
- graph    {{"op":"graph","id":"g","nodes":[{{"id":"A","x":10,"y":20}},...],"edges":[["A","B",4],...],"directed":false}}  x,y in 0..100, max 8 nodes
- table    {{"op":"table","id":"m","title":"hash map · seen","cols":["key","value"],"rows":[["3","0"]],"room":3,"icon":"db"}}   room = empty rows to grow into
- grid     {{"op":"grid","id":"d","rows":3,"cols":4,"values":[["0","",""]],"colh":["","a","b"],"rowh":["",...]}}   DP tables / matrices
- stack    {{"op":"stack","id":"s","kind":"stack|queue","items":["main()"]}}
- memory   {{"op":"memory","id":"mem","stack":[{{"name":"p","value":"0x5f20"}}],"heap":[{{"id":"h1","label":"int[8]","value":"1 3 4 5"}}]}}
- flow     {{"op":"flow","id":"fl","nodes":[{{"label":"Browser","icon":"laptop"}},{{"label":"DNS","icon":"globe"}}],"dir":"down|right"}}
- icons    {{"op":"icons","id":"p","items":[{{"icon":"user","label":"alex"}}]}}    icons: user users phone laptop db server lock key globe cloud cpu file mail clock bulb gear warn bug book brain chart shield box hash blender link
- code     {{"op":"code","id":"code","lang":"python|cpp|java|js|go","lines":[3-12 lines, max 44 chars each, must run/compile]}}
- term     {{"op":"term","id":"tm","lines":["$ g++ main.cpp && ./a.out"]}}
- formula  {{"op":"formula","id":"f","text":"depth = max(left, right) + 1","note":"optional grey line","place":"upper"}}   one line, max 30 chars
- counter  {{"op":"counter","id":"c","value":0,"label":"checks","place":"upper"}}
- card     {{"op":"card","id":"k","title":"hash function","text":"SHA-256","sub":"optional","icon":"hash"}}
- plot     {{"op":"plot","id":"pl","points":[[1,2,0],[7,8,1]],"xlabel":"size","ylabel":"price"}}   x,y in 0..10, third = class 0/1/2

CHANGES:
- array/bars: {{"op":"ptr","id":"a","name":"i","at":0}} (create or move a pointer) · {{"op":"mark","id":"a","at":[2,4],"tone":"good|bad|focus|info|dim"}}
  {{"op":"swap","id":"a","a":1,"b":4}} · {{"op":"set","id":"a","at":2,"value":"9"}} · {{"op":"range","id":"a","from":2,"to":5,"label":"lo..hi"}} · {{"op":"reset","id":"a"}}
- tree: {{"op":"visit","id":"t","at":[0,1,3],"tone":"focus"}} (one after another) · {{"op":"badge","id":"t","values":{{"3":"1","4":"1"}}}} (numbers next to nodes)
  {{"op":"ghost","id":"t","label":"0"}} (dashed empty children) · {{"op":"reset","id":"t"}}
- graph: {{"op":"visit","id":"g","node":["A","B"]}} · {{"op":"edge","id":"g","edges":[["A","B"]],"tone":"good"}} · {{"op":"badge","id":"g","values":{{"B":"4"}}}} · {{"op":"packet","id":"g","from":"A","to":"B","label":"pkt"}}
- table: {{"op":"add","id":"m","row":["9","1"],"tone":"info"}} · {{"op":"mark","id":"m","at":[2],"tone":"good"}} · {{"op":"set","id":"m","row":0,"col":1,"value":"x"}}
- grid: {{"op":"set","id":"d","r":1,"c":2,"value":"3","tone":"good"}} · {{"op":"mark","id":"d","cells":[[1,2]],"tone":"focus"}}
- stack: {{"op":"push","id":"s","value":"f(3)"}} · {{"op":"pop","id":"s"}}
- memory: {{"op":"link","id":"mem","from":"p","to":"h1"}} · {{"op":"free","id":"mem","block":"h1"}} · {{"op":"set","id":"mem","name":"p","value":"dangling"}}
- flow: {{"op":"packet","id":"fl","from":0,"to":2,"label":"GET /"}} · {{"op":"mark","id":"fl","at":[1]}}
- code: {{"op":"line","id":"code","line":5,"note":"max 20 chars"}} (highlight a line) · {{"op":"lines","id":"code"}} (show all again)
- term: {{"op":"add","id":"tm","text":"Segmentation fault","tone":"bad"}}
- formula/card/counter: {{"op":"set","id":"f","text":"need = 13 - 3 = 10"}} · {{"op":"set","id":"c","value":15,"tone":"bad","label":"checks"}}
- plot: {{"op":"draw","id":"pl","x1":0,"y1":1,"x2":10,"y2":9}} (a line) · {{"op":"circle","id":"pl","x":5,"y":5,"r":2}} · {{"op":"add","id":"pl","points":[[3,4,1]]}}
- any object: {{"op":"stamp","id":"a","kind":"check|cross"}} · {{"op":"note","id":"a","text":"short italic note","side":"below|above"}}
  {{"op":"focus","id":["a"]}} / {{"op":"unfocus"}} · {{"op":"clear","id":"a"}} or {{"op":"clear","id":"all"}}

Rules:
- Beat 1 is the hook: a title op plus a line that makes people stay (a question, a surprising fact, a challenge). No "In this video".
- Use a concrete example with real values (named people, a specific array, a specific request) and walk through it step by step.
  Every step the narrator describes must be visible: if he says "move to the next number", a pointer moves.
- 4-6 chapters. End with a short chapter showing the key code (if the topic has code) and one takeaway line.
- Total narration 260-360 words. One idea per beat. Don't repeat the same op pattern more than 5 times in a row.
- Spoken lines: no code symbols. Say "O(n)" style math as O(n) (the voice reads it), say C++ as C++.
- No invented statistics. If unsure about a detail, leave it out.
{roota}
Do not end with a call to follow; the video adds its own end card.

Example of the shape (a different topic, shortened):
{example}
"""

EXAMPLE = """{"title":"Max depth of a binary tree","kicker":"Interview classic","beats":[
 {"say":"How deep is this family tree? Most people count it wrong.","keys":["wrong."],"do":[{"op":"title","id":"hook","text":"How deep is it?","keys":["deep"]}]},
 {"chapter":"The problem","say":"Rose has two kids, Ann and Ben.","keys":["Rose"],"do":[{"op":"tree","id":"t","nodes":["Rose","Ann","Ben","Cal","Dee",null,"Eve"]},{"op":"visit","id":"t","at":[0],"when":"Rose"},{"op":"visit","id":"t","at":[1,2],"when":"Ann"}]},
 {"say":"Depth is the longest path from the top to a leaf.","keys":["longest"],"do":[{"op":"reset","id":"t"},{"op":"visit","id":"t","at":[0,1,3],"tone":"good","when":"longest"},{"op":"counter","id":"c","value":3,"label":"depth","place":"upper","when":"leaf."}]},
 {"chapter":"The trick","say":"Ask each person one question: how deep is your side?","keys":["one","question:"],"do":[{"op":"clear","id":"c"},{"op":"reset","id":"t"},{"op":"formula","id":"f","text":"depth = max(left, right) + 1","place":"upper","when":"question"}]},
 {"say":"Empty spots answer zero.","keys":["zero."],"do":[{"op":"ghost","id":"t","label":"0","when":"empty"}]},
 {"say":"Leaves get max of zero and zero, plus one.","keys":["plus","one."],"do":[{"op":"badge","id":"t","values":{"3":"1","4":"1","6":"1"},"when":"leaves"}]}
]}"""

REVIEW = """You are a strict senior engineer reviewing a lesson script before it goes to thousands of students.
Check EVERY technical claim, number, complexity, index and line of code (does it compile/run, is the algorithm right).
Check that every op matches what is being said at that moment and refers to an object that exists, with valid indices.
Fix anything wrong, misleading or out of sync. Keep the same JSON shape, keep 260-360 spoken words, return the corrected JSON only.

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
    """Structure checks the AI can fix on a retry: beats, ops, ids, indices, code size, length."""
    beats = lesson.get("beats") or []
    if not (12 <= len(beats) <= 32):
        raise ValueError(f"need 16-26 beats, got {len(beats)}")
    sizes: dict[str, tuple[str, int]] = {}          # id -> (type, size)
    words, visual, chapters = 0, 0, 0
    for i, b in enumerate(beats):
        say = re.sub(r"[`*_#]", "", str(b.get("say", ""))).strip()
        if not say:
            raise ValueError(f"beat {i}: empty say")
        if len(say.split()) > 24:
            raise ValueError(f"beat {i}: say is {len(say.split())} words; keep beats to one short sentence (max 18)")
        b["say"] = say
        words += len(say.split())
        chapters += bool(b.get("chapter"))
        b["keys"] = [k for k in (b.get("keys") or []) if isinstance(k, str)][:4]
        for o in b.get("do") or []:
            op, oid = o.get("op"), o.get("id")
            if op not in CREATE | CHANGE:
                raise ValueError(f"beat {i}: unknown op {op!r}")
            if op in CREATE:
                if not oid:
                    raise ValueError(f"beat {i}: {op} needs an id")
                n = {"array": len(o.get("values") or []), "bars": len(o.get("values") or []), "tree": len(o.get("nodes") or []),
                     "code": len(o.get("lines") or o.get("code") or []), "table": len(o.get("rows") or []),
                     "flow": len(o.get("nodes") or o.get("items") or [])}.get(op, 0)
                if op in ("array", "bars") and not 2 <= n <= 12:
                    raise ValueError(f"beat {i}: {op} needs 2-12 values")
                if op == "tree" and not 1 <= n <= 15:
                    raise ValueError(f"beat {i}: tree needs 1-15 nodes")
                if op == "code":
                    lines = o.get("lines") or o.get("code") or []
                    if not 1 <= len(lines) <= 14:
                        raise ValueError(f"beat {i}: code needs 1-14 lines")
                    o["lines"] = [str(x)[:56] for x in lines]
                sizes[oid] = (op, n)
                visual += op in VISUAL
                continue
            if op in ("clear", "unfocus", "focus"):
                ids = [] if oid in (None, "all") else ([oid] if isinstance(oid, str) else list(oid))
                for x in ids:
                    sizes.pop(x, None) if op == "clear" else None
                continue
            if oid not in sizes:
                raise ValueError(f"beat {i}: {op} uses id {oid!r} which is not on screen (create it first)")
            typ, n = sizes[oid]
            idx = []
            for key in ("at", "a", "b", "from", "to"):
                v = o.get(key)
                if v is None or (op == "packet" and typ == "graph"):
                    continue
                idx += v if isinstance(v, list) else [v]
            if typ in ("array", "bars", "tree", "flow") and op not in ("note", "stamp", "clear"):
                for v in idx:
                    if not isinstance(v, int) or not 0 <= v < n:
                        raise ValueError(f"beat {i}: {op} index {v!r} is outside {oid} (0..{n - 1})")
            if typ == "tree" and op == "badge":
                for k in (o.get("values") or {}):
                    if not str(k).isdigit() or not 0 <= int(k) < n:
                        raise ValueError(f"beat {i}: badge node {k!r} is outside tree {oid}")
            if typ == "code" and op == "line" and not 1 <= int(o.get("line") or 0) <= n:
                raise ValueError(f"beat {i}: code line {o.get('line')} does not exist")
    if chapters < 3:
        raise ValueError("use at least 3 chapters")
    if visual < 1:
        raise ValueError("needs at least one visual object (array, tree, table, code, graph ...)")
    if not 200 <= words <= 420:
        raise ValueError(f"narration is {words} words; aim for 260-360")


def draft(topic: str | None = None) -> Path:
    """Write one lesson script into lessons/drafts/. Returns its folder."""
    ch, state = channel(), _state()
    topic, cat = next_topic(state, topic)
    roota = ""
    if random.random() < float(ch.get("roota_mentions") or 0) and cat in ("cpp", "systems"):
        roota = ("- Optional, only if it fits naturally: one short line saying tools like Roota (tryroota.dev, coming soon) "
                 "trace a crash back to its root cause. No other promotion.")
    system = SYSTEM.format(name=ch.get("name", ""), tagline=ch.get("tagline", ""))
    prompt = PROMPT.format(topic=topic, cat=cat, roota=roota, example=EXAMPLE)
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
    lines = [f"# {lesson['title']}", f"*{lesson.get('category', '')} · {lesson.get('topic', '')}*", ""]
    for i, b in enumerate(lesson["beats"], 1):
        if b.get("chapter"):
            lines += [f"### {b['chapter']}", ""]
        lines.append(f"**{i}.** {b['say']}")
        for o in b.get("do") or []:
            if o.get("op") == "code":
                lines.append("```" + str(o.get("lang", "")) + "\n" + "\n".join(o.get("lines") or []) + "\n```")
            else:
                rest = {k: v for k, v in o.items() if k not in ("op", "id")}
                lines.append(f"<sub>{o.get('op')} {o.get('id', '')} {json.dumps(rest, ensure_ascii=False)[:160]}</sub>")
        lines.append("")
    return "\n".join(lines)


def review_body(lesson: dict, folder: Path) -> str:
    words = sum(len(b["say"].split()) for b in lesson["beats"])
    rel = folder.relative_to(ROOT).as_posix()
    repo, branch = os.getenv("GITHUB_REPOSITORY", ""), os.getenv("GITHUB_REF_NAME") or "main"
    return f"""**New lesson script** ({len(lesson['beats'])} beats, {words} spoken words, about {round(words / 2.6) + 6} s).

Reply with one of these:
- `/approve` renders it (about 30 min) and queues it for the next weekday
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
    body = f"""**Today's lesson: {lesson['title']}**. Post it as an Instagram Reel, then close this issue.

## Instagram Reel (video: {link('video.mp4')})
```
{lesson.get('instagram_caption', '').strip()}

Follow {ch.get('handle', '')} for a new lesson every weekday.

{tags}
```
<details><summary>Optional: same video on LinkedIn, X, YouTube Shorts or TikTok</summary>

LinkedIn
```
{lesson.get('linkedin_text', '').strip()}

{tags}
```
X
```
{(lesson.get('x_text') or '').strip()} {('#' + lesson['hashtags'][0].lstrip('#')) if lesson.get('hashtags') else ''}
```
</details>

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
