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
CATS = ["dsa", "ai", "backend", "design", "devops", "dsa", "systems", "swe", "cpp", "fundamentals"]
CREATE = {"title", "tree", "array", "bars", "table", "code", "formula", "counter", "graph", "flow", "memory", "grid",
          "stack", "term", "card", "icons", "plot", "character"}
CHANGE = {"pose", "say", "react", "clear", "move", "focus", "unfocus", "stamp", "note", "visit", "reset", "badge", "ghost", "mark", "dim", "set",
          "text", "swap", "ptr", "range", "add", "push", "pop", "line", "lines", "edge", "packet", "link", "free", "draw", "circle"}
VISUAL = CREATE - {"title", "formula", "counter", "card", "character"}
WHO = {"dex", "maya", "ben", "zoe", "vex"}
MARKS = {"office": {"desk", "desk2", "board", "board2", "center", "left", "right", "front", "door"},
         "devroom": {"desk", "center", "left", "right", "front", "stand", "door"},
         "serverroom": {"rack", "center", "left", "right", "door"},
         "cafe": {"counter", "line1", "line2", "line3", "line4", "table", "center", "left", "right", "door"},
         "stage": {"center", "left", "right", "board"}}
SHOTS = {"wide", "medium", "close", "two", "over", "screen", "board", "rack", "top"}
ACTS = {"idle", "wave", "point", "explain", "think", "shrug", "shocked", "happy", "sad", "type", "facepalm", "cross", "phone"}
SCREENS = {"main", "main2", "board", "menu", "pos", "big"}
OPS3D = {"scene", "cast", "shot", "act", "walk", "look", "turn", "stand", "leave", "screen", "rack", "pop", "label", "packet"}


def _check3d(i: int, o: dict, st: dict) -> None:
    op = o.get("op")
    if op == "scene":
        if o.get("set") not in MARKS:
            raise ValueError(f"beat {i}: scene set must be one of {sorted(MARKS)}")
        st["set"], st["here"] = o["set"], set()
        return
    if not st.get("set"):
        raise ValueError(f"beat {i}: {op} before any scene; start 3D chapters with a scene op")
    who = str(o.get("who") or "").lower()
    if op in ("cast", "act", "say", "walk", "look", "turn", "stand", "leave"):
        if who not in WHO:
            raise ValueError(f"beat {i}: who must be one of {sorted(WHO)}")
        if op == "cast":
            if o.get("at") not in MARKS[st["set"]]:
                raise ValueError(f"beat {i}: mark {o.get('at')!r} is not in {st['set']} ({sorted(MARKS[st['set']])})")
            st["here"].add(who)
            st["cast"].add(who)
        elif who not in st["here"]:
            raise ValueError(f"beat {i}: {who} is not in this scene; cast them first")
    if op == "walk" and o.get("to") not in MARKS[st["set"]]:
        raise ValueError(f"beat {i}: walk target {o.get('to')!r} is not a mark in {st['set']}")
    if op == "act" and o.get("do") not in ACTS:
        raise ValueError(f"beat {i}: act do must be one of {sorted(ACTS)}")
    if op == "say":
        t = str(o.get("text") or "")
        if not t or len(t) > 48:
            raise ValueError(f"beat {i}: say text must be 1-40 characters")
        if o.get("do") and o["do"] not in ACTS:
            raise ValueError(f"beat {i}: say do must be one of {sorted(ACTS)}")
    if op == "shot":
        if o.get("type", "medium") not in SHOTS:
            raise ValueError(f"beat {i}: shot type must be one of {sorted(SHOTS)}")
        for k in ("on", "with"):
            w = o.get(k)
            if w and str(w).lower() in WHO and str(w).lower() not in st["here"]:
                raise ValueError(f"beat {i}: shot {k}={w} but they are not in this scene")
    if op == "screen":
        if o.get("name") not in SCREENS:
            raise ValueError(f"beat {i}: screen name must be one of {sorted(SCREENS)}")
        o["lines"] = [str(x)[:34] for x in (o.get("lines") or [])][:7]
    if op == "pop" and len(str(o.get("text") or "")) > 20:
        raise ValueError(f"beat {i}: pop text max 16 characters")


SYSTEM = """You write the scripts for "{name}" ({tagline}): 90-130 second animated 3D story episodes that teach tech.
Every episode follows DEX, a young software engineer (orange hoodie, headphones), through a real work problem.
The topic is never taught in the abstract: Dex hits a concrete problem at work, tries the obvious thing, it breaks or is
too slow, someone (or Dex himself) has a better idea, and THEN the video explains the idea step by step with clear
visuals, shows it fixing Dex's problem, and ends on the key code or takeaway.
Recurring cast (same characters every episode, only their role in the story changes):
  dex  - Dex, the main character. Curious, a bit impatient, learns something every episode.
  maya - Maya, senior engineer and mentor. Calm, asks the question that unlocks the idea.
  ben  - Ben, the boss / product manager. Brings the pressure: slow app, angry customers, deadlines.
  zoe  - Zoe, junior dev, a customer, a user, a teammate - whatever the story needs.
  vex  - Vex, the hacker in a hood. Use only for security topics.
Being CORRECT matters more than anything: every claim, number, index and line of code must be right.
Plain spoken English, short sentences, warm and curious tone, a little humour, no hype, no emojis."""

PROMPT = """Write one Dex episode (90-130 seconds) that teaches: {topic}
Category: {cat}

Return JSON:
{{
 "title": "episode title (max 50 chars), e.g. Dex and the slow order search",
 "kicker": "2-3 word series label shown above chapter names, e.g. Binary search",
 "beats": [ 16-26 beats in order ],
 "instagram_caption": "1-2 short lines that make people want to watch. No hashtags.",
 "thumbnail": {{"label": "topic in 1-3 words, max 18 chars, e.g. BINARY SEARCH",
               "before": "optional: the bad number, max 10 chars, e.g. 1,000,000",
               "after": "optional: the good number, max 6 chars, e.g. 20",
               "after_unit": "optional unit for after, max 10 chars, e.g. checks",
               "line": "if there is no before/after number: a 2-5 word hook, max 26 chars, e.g. Why your API crashed",
               "who": "dex|maya|ben|zoe|vex (usually dex)", "pose": "shocked|happy|think|point|facepalm|explain"}},
 "youtube_title": "YouTube Shorts title, max 70 chars: the searchable topic first, then the story hook, e.g. Binary search explained in 90 seconds (Dex fixes a slow search). No hashtags, no emojis.",
 "youtube_description": "2-3 short sentences: what the viewer learns, using the words people search for (topic name, complexity, interview), then one line inviting a comment. No hashtags.",
 "linkedin_text": "3-6 short lines teaching the core idea. No hashtags.",
 "x_text": "one or two sentences, max 200 chars, no hashtags, no links",
 "hashtags": [5 relevant hashtags without #, most specific first]
}}

A beat: {{"chapter": "optional, starts a new chapter, 1-3 words", "kicker": "optional label above it",
          "say": "ONE short narrated sentence, 4-18 words", "keys": ["1-3 words from say to colour in the subtitle"],
          "do": [ ops that happen while it is spoken ]}}
Each op may carry "when": "a word from that beat's say" (the op lands on that word). Give "when" to most ops.

STORY SHAPE (5-6 chapters):
 1. "The problem"  (3D) Dex at work, something goes wrong or is too slow. Concrete numbers. Ben or a user brings the pressure.
 2. "Why"          (2D visuals over the dimmed 3D) show exactly why Dex's first approach is slow/broken.
 3. "The idea"     (3D) Maya (or Dex himself) has the insight. Short speech bubbles, reactions.
 4. "How it works" (2D visuals) teach the idea step by step on a concrete example. This is the heart of the episode.
 5. "The fix"      (3D) Dex applies it, the screen goes green, Ben/Zoe reacts. Maybe one caveat from Maya.
 6. "The code"     (2D code panel) the key lines, highlighted one by one. Skip for topics without code.
3D chapters: 3-6 beats each. Teaching chapters: as long as needed. The narrator describes; characters talk in SHORT bubbles.

3D OPS (scenes with the characters):
- {{"op":"scene","set":"office|devroom|serverroom|cafe|stage"}}   first op of every 3D chapter; also {{"op":"clear","id":"all"}} first if 2D visuals were on screen
   office: marks desk (seated at a computer), desk2 (second computer), board, board2 (by the whiteboard), center, left, right, front, door
   devroom (night, home desk): desk, center, left, right, front, stand, door
   serverroom: rack (by the special server rack), center, left, right, door
   cafe (good for queues, caches, orders): counter (barista), line1..line4 (a queue), table, center, left, right, door
   stage (abstract, big screen behind): center, left, right, board
- {{"op":"cast","who":"dex","at":"desk","pose":"type","face":"camera|left|right|<who>"}}   put a character on a mark (desk marks seat them)
- {{"op":"shot","type":"wide|medium|close|two|over|screen|board|rack|top","on":"dex","with":"maya","move":"push|pull|orbit|still"}}
   wide = everyone, medium = waist up, close = face (reactions), two = two people talking, over = over Dex's shoulder to his screen,
   screen/board = the computer screen / whiteboard full frame. Change shot every 1-2 beats; start each 3D chapter wide.
- {{"op":"walk","who":"ben","to":"center","face":"dex"}}  {{"op":"look","who":"dex","at":"maya"}}  {{"op":"stand","who":"dex"}}  {{"op":"leave","who":"vex"}}
- {{"op":"act","who":"dex","do":"idle|wave|point|explain|think|shrug|shocked|happy|sad|type|facepalm|cross|phone"}}
- {{"op":"say","who":"maya","text":"max 40 chars","do":"optional act"}}   speech bubble above the head, mouth moves
- {{"op":"screen","name":"main|main2|board|menu|pos|big","lines":["max 6 lines, max 28 chars"],"tone":"ok|code|error|good|title|board"}}
   main = Dex's computer (office/devroom), board = office whiteboard (tone board), big = stage screen, menu/pos = cafe
- {{"op":"pop","text":"max 16 chars","tone":"bad|good|focus|info"}}   big pop-up text (e.g. "3.2 seconds", "20 checks")
- {{"op":"rack","state":"error|ok","unit":3}}   {{"op":"label","on":"rack|dex|main","text":"API server"}}
- {{"op":"packet","from":"dex","to":"rack","label":"GET /orders","tone":"focus|bad|good"}}   a glowing packet travels (requests, messages)

TEACHING VISUALS (2D, shown over the dimmed 3D scene; clear them before the next 3D chapter):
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
- character {{"op":"character","id":"ch","people":[{{"name":"Alex","look":"hoodie","color":"teal","holds":"laptop"}},{{"name":"attacker","look":"hacker"}}]}}
             1-3 animated people. look: hoodie shirt cap bun glasses hacker · color: teal gold violet red green blue grey dark · holds: laptop phone coffee (optional) · skin: 0-3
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
- character: {{"op":"say","id":"ch","who":0,"text":"max 40 chars"}} (speech bubble, mouth moves) ·
  {{"op":"pose","id":"ch","who":1,"pose":"idle|wave|point|think|happy|shrug|shocked|sad|type|hold"}}
- any object: {{"op":"stamp","id":"a","kind":"check|cross"}} · {{"op":"note","id":"a","text":"short italic note","side":"below|above"}}
  {{"op":"focus","id":["a"]}} / {{"op":"unfocus"}} · {{"op":"clear","id":"a"}} or {{"op":"clear","id":"all"}}

Rules:
- Beat 1 is the hook, in 3D: Dex in a situation with a concrete number or stake ("the checkout takes 9 seconds").
- The story must make the USE CASE obvious: why would a real engineer need this?
- Use concrete values everywhere (order IDs, milliseconds, user names) and walk through the example step by step in 2D.
  Every step the narrator describes must be visible: if he says "drop the left half", the range moves.
- Max 3 2D objects at once. Total narration 240-340 words. One idea per beat.
- Spoken lines: no code symbols; say O(n) style math as O(n); say C++ as C++.
- No invented statistics about the real world; story numbers (Dex's 912,402 checks) are fine.
{roota}
Do not end with a call to follow; the video adds its own end card.

Example of the shape (shortened):
{example}
"""

EXAMPLE = json.dumps(json.loads((ROOT / "examples" / "lesson_dex_binary_search.json").read_text(encoding="utf-8"))["beats"][:9], ensure_ascii=False) \
    if (ROOT / "examples" / "lesson_dex_binary_search.json").exists() else ""

REVIEW = """You are a strict senior engineer reviewing a lesson script before it goes to thousands of students.
Check EVERY technical claim, number, complexity, index and line of code (does it compile/run, is the algorithm right).
Check that every op matches what is being said at that moment and refers to an object or character that exists, with valid indices.
Check the story: Dex's problem must be a believable use case for the idea, and the fix must really solve it.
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
            state["cat"] = (state.get("cat", 0) + k + 1) % len(CATS)
            return random.choice(left[:4]), cat
    state["done"] = []                                   # everything taught: start over with fresh angles
    return next_topic(state)


labels: dict = {}


def _fix_refs(i: int, o: dict, sizes: dict) -> bool:
    """Repair references into arrays / trees / flows before checking them. Models often point at a node by its
    label ("3") instead of its position, or one past the end. Map labels to positions, drop indices that still do
    not exist, and drop the op (return False) only when nothing valid is left. Never fails the whole lesson."""
    oid = o.get("id")
    if not isinstance(oid, str) or oid not in sizes:
        return True
    typ, n = sizes[oid]
    if typ not in ("array", "bars", "tree", "flow") or o.get("op") in ("note", "stamp", "clear", "unfocus", "focus"):
        return True
    names = labels.get(oid) or []

    def fix(v):
        if isinstance(v, bool):
            return None
        if isinstance(v, int) and 0 <= v < n:
            return v
        sv = str(v).strip()
        if sv.lstrip("-").isdigit() and 0 <= int(sv) < n and not (typ == "tree" and sv in names and names.index(sv) != int(sv)):
            return int(sv)
        if sv in names:                                      # a label: use the position of that node / value
            return names.index(sv)
        return None
    changed = False
    for key in ("at", "a", "b", "from", "to"):
        v = o.get(key)
        if v is None or (o.get("op") == "packet" and typ == "graph"):
            continue
        if isinstance(v, list):
            good = [x for x in (fix(x) for x in v) if x is not None]
            changed |= len(good) != len(v)
            if not good:
                print(f"  beat {i}: dropped {o.get('op')} on {oid} (no valid positions)")
                return False
            o[key] = good
        else:
            g = fix(v)
            if g is None:
                print(f"  beat {i}: dropped {o.get('op')} on {oid} ({key}={v!r} is not in it)")
                return False
            o[key] = g
    if typ == "tree" and o.get("op") == "badge" and isinstance(o.get("values"), dict):
        vals = {}
        for k, val in o["values"].items():
            g = fix(k)
            if g is not None:
                vals[str(g)] = val
        if not vals:
            print(f"  beat {i}: dropped badge on {oid} (no matching nodes)")
            return False
        o["values"] = vals
    if changed:
        print(f"  beat {i}: repaired positions in {o.get('op')} on {oid}")
    return True


def _zero_based_code(beats: list) -> set:
    """Code panels whose highlight ops count lines from 0 (models do this a lot). Those get shifted by one."""
    seen: dict = {}
    for b in beats:
        for o in b.get("do") or []:
            if o.get("op") == "line" and isinstance(o.get("id"), str):
                try:
                    seen.setdefault(o["id"], []).append(int(o.get("line")))
                except (TypeError, ValueError):
                    pass
    return {k for k, v in seen.items() if v and min(v) == 0}


def validate(lesson: dict) -> None:
    """Structure checks the AI can fix on a retry: beats, ops, ids, indices, code size, length."""
    labels.clear()
    beats = lesson.get("beats") or []
    if not (12 <= len(beats) <= 32):
        raise ValueError(f"need 16-26 beats (one short sentence each), got {len(beats)}")
    zero = _zero_based_code(beats)
    sizes: dict[str, tuple[str, int]] = {}          # id -> (type, size)
    st3: dict = {"set": None, "here": set(), "cast": set()}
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
        kept = []
        for o in b.get("do") or []:
            if not _fix_refs(i, o, sizes):                   # a small visual slip (e.g. a badge on a node that is not there): drop that one op
                continue
            kept.append(o)
            op, oid = o.get("op"), o.get("id")
            if op in OPS3D or (op in ("say", "act") and o.get("who") and not oid):
                _check3d(i, o, st3)
                continue
            if op not in CREATE | CHANGE:
                raise ValueError(f"beat {i}: unknown op {op!r}")
            if op in CREATE:
                if not oid:
                    raise ValueError(f"beat {i}: {op} needs an id")
                n = {"array": len(o.get("values") or []), "bars": len(o.get("values") or []), "tree": len(o.get("nodes") or []),
                     "code": len(o.get("lines") or o.get("code") or []), "table": len(o.get("rows") or []),
                     "flow": len(o.get("nodes") or o.get("items") or []), "character": len(o.get("people") or [])}.get(op, 0)
                if op == "character" and not 1 <= n <= 3:
                    raise ValueError(f"beat {i}: character needs 1-3 people")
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
                labels[oid] = [None if x is None else str(x).strip() for x in (o.get("nodes") or o.get("values") or o.get("items") or [])]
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
            if typ == "character" and op in ("say", "pose", "react") and not 0 <= int(o.get("who") or 0) < n:
                raise ValueError(f"beat {i}: {op} who={o.get('who')} but {oid} has {n} people")
            if typ == "code" and op == "line":
                try:
                    ln = int(o.get("line")) + (oid in zero)
                except (TypeError, ValueError):
                    ln = 0
                if not 1 <= ln <= n:                         # highlight on a line that is not there: drop just that op
                    print(f"  beat {i}: dropped highlight of line {o.get('line')} on {oid} ({n} lines)")
                    kept.pop()
                    continue
                o["line"] = ln
        b["do"] = kept
    if chapters < 3:
        raise ValueError("use at least 3 chapters")
    if "dex" not in st3["cast"]:
        raise ValueError("Dex must appear: every episode is a Dex story (cast dex in a 3D scene)")
    if visual < 1:
        raise ValueError("needs at least one visual object (array, tree, table, code, graph ...)")
    if not 180 <= words <= 400:
        raise ValueError(f"narration is {words} words; aim for 240-340")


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
            first = complete_json(system, prompt)
            backup = json.loads(json.dumps(first))
            try:                                         # the review pass sometimes shortens or breaks a good draft
                lesson = complete_json(system, REVIEW.format(lesson=json.dumps(first, ensure_ascii=False)))
                validate(lesson)
            except Exception as e:
                print(f"  reviewed version rejected ({e}); checking the first draft")
                lesson = backup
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


def youtube_text(lesson: dict, ch: dict) -> tuple[str, str]:
    """Ready-to-paste YouTube Shorts title and description (falls back to the other captions)."""
    title = (lesson.get("youtube_title") or lesson.get("title") or "").strip()
    if len(title) > 100:
        title = title[:97].rstrip() + "..."
    desc = (lesson.get("youtube_description") or lesson.get("linkedin_text") or lesson.get("instagram_caption") or "").strip()
    tags = " ".join("#" + t.lstrip("#") for t in (lesson.get("hashtags") or [])[:4])
    body = f"{desc}\n\nNew Dex episode every weekday. Subscribe so you don't miss the next one.\n\n{tags} #shorts".strip()
    return title, body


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
    vurl = (dest / "video_url.txt").read_text(encoding="utf-8").strip() if (dest / "video_url.txt").exists() else ""
    link = lambda f: (f"[download {f}]({vurl})" if f == "video.mp4" and vurl     # noqa: E731
                      else f"[{f}](https://github.com/{repo}/raw/{branch}/{rel}/{f})")
    tags = " ".join("#" + t.lstrip("#") for t in (lesson.get("hashtags") or [])[:5])
    ch = channel()
    yt_title, yt_desc = youtube_text(lesson, ch)
    body = f"""**Today's lesson: {lesson['title']}**. Post it as an Instagram Reel and a YouTube Short, then close this issue.

## Instagram Reel (video: {link('video.mp4')})
```
{lesson.get('instagram_caption', '').strip()}

Follow {ch.get('handle', '')} for a new lesson every weekday.

{tags}
```
## YouTube Shorts (same video: {link('video.mp4')})
**Title**
```
{yt_title}
```
**Description**
```
{yt_desc}
```
Then pin a comment asking a question (e.g. "What should Dex learn next?") and reply to the first comments.

<details><summary>Optional: same video on LinkedIn, X or TikTok</summary>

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

Thumbnail / cover (use it for both the Reel cover and the YouTube Short): {link('image.jpg')}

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
