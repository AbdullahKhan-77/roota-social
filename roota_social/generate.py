"""Write a new post (copy + image spec) with a free LLM, then render its images.

Output: queue/<date>-<slug>/post.json, image(s), PREVIEW.md
"""
from __future__ import annotations

import datetime as dt
import json
import random
import re
from pathlib import Path

import yaml

from .llm import complete_json
from .render import ROOT, load_brand, render_post

QUEUE, PUBLISHED, STATE = ROOT / "queue", ROOT / "published", ROOT / "content" / "state.json"

SCHEMAS = {
    "hook": """visual = {"pill": "2-3 word series label", "kicker": "short eyebrow, max 30 chars",
  "headline": "punchy headline, max 60 chars", "highlight": "2-4 words copied EXACTLY from headline to style in accent italic",
  "subline": "one supporting sentence, max 120 chars", "terminal_line": "optional crash signal shown as an on-call alert, max 38 chars, e.g. SIGNAL 11 (SIGSEGV) at 0x7f3a9c",
  "alert_title": "optional, e.g. matching-engine crashed", "alert_time": "optional, e.g. 3:07 AM"}""",
    "crash_fix": """visual = {"pill": "...", "kicker": "max 30 chars", "title": "max 55 chars, about the WHY or the proof", "highlight": "2-4 words copied EXACTLY from title",
  "language": "cpp", "service": "e.g. matching-engine or session-svc", "signal": "e.g. SIGNAL 11 (SIGSEGV) at 0x60b82188d451",
  "trace_title": "e.g. session-svc · SIGSEGV", "trace_lines": [4-5 realistic C++ stack frames, each max 46 chars],
  "culprit_index": 0-based index of the frame where it crashed,
  "file_ref": "file:line where it crashed, e.g. db/pool.cpp:212",
  "evidence": [{"k": "Crash type", "v": "null pointer read"}, {"k": "Bad value", "v": "config->db == nullptr"}, {"k": "Set in", "v": "Config::init() config.cpp:88"}]  (exactly 3 rows, v max 34 chars),
  "root_cause": "one plain-English sentence explaining WHY, may use `code` in backticks, max 100 chars",
  "short_cause": "max 50 chars version of root_cause, no backticks",
  "fix_diff": [{"op": "-", "code": "old line"}, {"op": "+", "code": "new line"}]  (2-3 lines total, each max 44 chars, real-looking C++),
  "verify": ["original crash replayed: no longer occurs", "214 / 214 tests pass", "ASan + UBSan clean"] (3 short lines, max 40 chars)}""",
    "stat": """visual = {"pill": "...", "kicker": "max 30 chars", "number": "short, e.g. 3x or $0 or 70%", "label": "what the number means, max 80 chars",
  "context": "one sentence, max 110 chars", "source": "real source if citing a real study, else omit",
  "bars": optional [{"label": "max 18 chars", "value": "max 8 chars", "pct": 0-100, "highlight": true for Roota}] (2-3 bars)}
  NEVER invent statistics presented as fact. Prefer non-numeric claims like "$0 extra AI spend".""",
    "note": """visual = {"pill": "...", "kicker": "max 30 chars", "quote": "a short statement in Roota's brand voice (a principle or a truth about crashes), max 140 chars, never first person",
  "highlight": "3-7 words copied EXACTLY from quote"}""",
    "explainer": """visual = {
  "service": "realistic C++ service name, e.g. orders-api", "signal": "e.g. SIGSEGV at 0x60b82188d451", "crash_fn": "e.g. ConnectionPool::acquire()",
  "hook":     {"say": "spoken opening line, 6-12 words, calm and concrete (a time, a service, a crash)", "hl": "1-2 words copied from say"},
  "problem":  {"say": "8-16 words: the stack trace tells you where, not why", "hl": "1-3 words copied from say", "pains": [3 short pains, max 24 chars each]},
  "cost":     {"say": "6-14 words: what that costs the team, no numbers or invented stats", "hl": "1-3 words copied from say"},
  "reveal":   {"say": "5-10 words introducing Roota, must contain the word Roota", "hl": "Roota"},
  "how":      {"say": "10-20 words on how Roota works, from the facts only", "steps": [3-4 step labels, max 16 chars each]},
  "product":  {"say": "10-20 words on what the engineer sees", "question": "what an engineer would type about this crash, max 48 chars",
               "answer": "one-sentence root cause, max 90 chars, no backticks",
               "evidence": [3 rows {"k": "Crash type"|"Bad value"|"Set in", "v": "max 30 chars"}],
               "crashes": [3 rows {"title": "max 40 chars", "sig": "SIGSEGV|SIGABRT|TSan", "svc": "service", "n": "event count"}],
               "code": [3 short real-looking C++ lines around the crash, max 40 chars each], "fix": [1-2 C++ lines of the fix, max 40 chars]},
  "features": {"say": "8-16 words: your servers, your AI, proven fixes (pick what fits the pillar)", "items": [3-4 short phrases, max 18 chars]},
  "vision":   {"say": "6-12 words, the closing thought before the call to action", "hl": "1-2 words copied from say"}}
  A narrator reads the "say" lines aloud in this order as one story (about 40 seconds in total), and the words appear on screen as she speaks.
  Write them to be heard: short sentences, plain spoken English, contractions are fine, no symbols, no code, no URLs, no hashtags, no numbers you invented.
  Do NOT write a call to action: code ends the film with "Join the waitlist at tryroota.dev". Roota is not live yet.""",
    "carousel": """visual = {"pill": "...", "slides": [
  {"type": "cover", "kicker": "...", "headline": "max 55 chars", "highlight": "words copied EXACTLY from headline", "subline": "max 70 chars"},
  {"type": "point", "n": 1, "title": "max 40 chars", "highlight": "", "body": "max 120 chars",
     "code": optional [2-4 short C++ lines, each max 40 chars], "language": "cpp"},
  ... 3 to 5 point slides ...,
  {"type": "cta", "kicker": "max 30 chars", "headline": "max 45 chars", "highlight": "words from headline", "body": "max 90 chars", "cta": "Join the waitlist"}]}""",
}

SYSTEM = """You are the social media lead for {name}, writing for LinkedIn and Instagram.
VOICE:
{voice}

PRODUCT FACTS (the ONLY claims you may make; obey the NEVER list strictly):
{knowledge}

Output ONLY valid JSON. No markdown fences."""

REVIEW = """You are Roota's strict brand reviewer. Check this draft post against the PRODUCT FACTS and NEVER list.
Fix anything that: makes a claim not in the facts, uses a NEVER item, argues with or mocks a competitor,
invents numbers/customers, says roadmap features exist today, drifts off its pillar, or pads with filler.
Also make the captions sound human and SHORT (LinkedIn 3-6 short lines, Instagram 1-3 lines, X one or two
sentences): no em dashes, emojis, hashtags, hype words or AI phrases like "unlock", "delve", "game-changer".
Keep the same JSON structure and keys, keep the format "{fmt}". Return the corrected JSON only.

DRAFT:
{draft}"""

BANNED = [r"start(ing)? (for )?free", r"sign ?up (now|today|free|for free)", r"free trial", r"try (it|roota)\b",
          r"available (now|today)", r"now live", r"(we|we've|we have) launched", r"get started", r"download (it|roota|now)",
          r"exact line", r"pinpoint", r"cheaper than", r"sentry alternative", r"\brust\b", r"game.?changer",
          r"revolution", r"\b10x\b", r"magic", r"replace (your )?engineers"]

PROMPT = """Write ONE new post.
Pillar: {pillar_name}
Brief: {brief}
{idea}
Visual format: {fmt}

Return JSON with exactly these keys:
{{
 "title": "short human-readable title, e.g. Use-after-free in Session::close() (not a slug)",
 "linkedin_text": "SHORT LinkedIn post: 3-6 short lines, 250-600 characters total. First line is the hook. One concrete detail (a real-looking crash, a value, a file). Do NOT write a call to action or the website: code adds 'Join the waitlist: tryroota.dev'. Roota is not live yet, never imply people can use it today. No hashtags.",
 "instagram_caption": "SHORT Instagram caption: 1-3 lines, 60-200 characters. Says what the image/video shows. No call to action (code adds the waitlist line). No hashtags.",
 "x_text": "X post: one or two sentences, max 200 characters, no links, no call to action, no hashtags.",
 "alt_text": "accessibility description of the image, max 200 chars",
 "format": "{fmt}",
 "visual": {{...}}
}}

Schema for visual:
{schema}

Example of a good visual for this format. It shows the FORMAT only: do NOT reuse its text, code,
function names, values or crash story:
{example}

{story}
ALREADY POSTED (never repeat these headlines, opening lines, angles or crash stories; find a fresh one):
{recent}

HOW THE CAPTIONS MUST SOUND (they must not read as AI-written):
- Write AS ROOTA, the product brand: third person about Roota ("Roota reads the dump"), "you" for the reader.
  Never "I", "me", "my", never "we're building", never founders, design partners, hiring or a personal story.
- Plain words, contractions, short sentences, some fragments, like a sharp on-call engineer, not a marketer.
- Specific beats clever: name the signal, the function, the value. No vague claims.
- No em dashes, no emojis, no hashtags, no bullet lists, no exclamation marks, no rhetorical triads.
- Never use: delve, unlock, unleash, elevate, game-changer, revolutionize, seamless, leverage, harness, landscape,
  realm, journey, empower, cutting-edge, robust, streamline, transformative, "in today's...", "let's dive in",
  "here's the thing", "it's not just X, it's Y", "imagine a world", "say goodbye to", "whether you're".
- Vary the opening: not always a question, not always "Your".
{voice}"""


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48] or "post"


def _history(n: int = 40) -> list[dict]:
    """What was already made (newest first): title, headline, first caption line, crash function."""
    out = []
    for d in sorted([*QUEUE.glob("*/post.json"), *PUBLISHED.glob("*/post.json")], key=lambda p: p.parent.name, reverse=True)[:n]:
        try:
            p = json.loads(d.read_text(encoding="utf-8"))
        except Exception:
            continue
        v = p.get("visual") or {}
        slides = v.get("slides") or [{}]
        head = (v.get("headline") or v.get("title") or v.get("quote") or v.get("label") or slides[0].get("headline")
                or (v.get("hook") or {}).get("say") or "")
        fn = v.get("crash_fn") or (v.get("trace_lines") or [""])[0] or p.get("scenario", "")
        out.append({"title": p.get("title", ""), "headline": head, "first": (p.get("linkedin_text") or "").split("\n")[0],
                    "fn": fn, "scenario": p.get("scenario", ""), "angle": p.get("angle", "")})
    return out


def _rotate(key: str, items: list, state: dict) -> tuple[int, object]:
    """Least-recently-used pick: remembers the last uses in state[key]."""
    used = state.setdefault(key, [])
    order = [i for i in range(len(items)) if i not in used] or [used[0]]
    i = random.choice(order[: max(1, len(order) // 2 + 1)]) if len(order) > 1 else order[0]
    used.append(i)
    state[key] = used[-max(1, len(items) - 1):]
    return i, items[i]


def _next_story(pillar: dict) -> tuple[dict | None, str | None]:
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"i": 0, "k": 0}
    scen = (yaml.safe_load((ROOT / "content" / "scenarios.yaml").read_text(encoding="utf-8")) or {}).get("scenarios") \
        if (ROOT / "content" / "scenarios.yaml").exists() else []
    story = _rotate("scn", scen, state)[1] if scen else None
    angles = pillar.get("angles") or []
    angle = _rotate("ang_" + pillar["id"], angles, state)[1] if angles else None
    STATE.write_text(json.dumps(state), encoding="utf-8")
    return story, angle


def _norm(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", (t or "").lower()).strip()


FIRST_PERSON = re.compile(r"\b(I|I'm|I've|I'd|I'll)\b|\b(?:[Mm]y|[Mm]ine|[Mm]e)\b")          # case-sensitive "I"
PERSONAL = re.compile(r"\bwe(?:'re| are) (?:still )?building\b|\bstill building\b|design partner|\bfounder\b"
                      r"|build(?:ing)? in public|\bour journey\b|\bwe'?re hiring\b|\bi'?m building\b", re.I)


def _personal(post: dict) -> str | None:
    """Roota speaks as a brand: reject first-person / founder / design-partner wording in the visible text."""
    v = post.get("visual") or {}
    texts = [post.get(k, "") for k in ("linkedin_text", "instagram_caption", "x_text")]
    texts += [str(v.get(k) or "") for k in ("headline", "subline", "quote", "kicker", "label", "title", "body")]
    for sl in v.get("slides") or []:
        texts += [str(sl.get(k) or "") for k in ("headline", "title", "body", "subline", "kicker")]
    for t in texts:
        m = FIRST_PERSON.search(t) or PERSONAL.search(t)
        if m:
            return (f'"{m.group(0)}" makes it sound like a person. Roota speaks as the product, in the third person: '
                    "no I/me/my, no founder, no 'we're building', no design partners.")
    return None


def _too_similar(post: dict, history: list[dict]) -> str | None:
    """Reject drafts that repeat an earlier headline, opening line or crash function."""
    import difflib
    v = post.get("visual") or {}
    slides = v.get("slides") or [{}]
    head = v.get("headline") or v.get("title") or v.get("quote") or v.get("label") or slides[0].get("headline") or ""
    first = (post.get("linkedin_text") or "").split("\n")[0]
    for h in history[:30]:
        for a, b, what in ((head, h["headline"], "headline"), (first, h["first"], "opening line")):
            if a and b and difflib.SequenceMatcher(None, _norm(a), _norm(b)).ratio() > 0.62:
                return f'the {what} "{a[:60]}" is too close to an earlier post ("{b[:60]}"). Write a different one.'
    return None


def _recent_titles(n: int = 25) -> list[str]:
    titles = []
    for d in sorted([*QUEUE.glob("*/post.json"), *PUBLISHED.glob("*/post.json")], reverse=True)[:n]:
        try:
            titles.append(json.loads(d.read_text(encoding="utf-8")).get("title", d.parent.name))
        except Exception:
            pass
    return titles


def _voice_block() -> str:
    from .captions import voice_examples
    ex = voice_examples()
    return ("\nMATCH THIS PERSON'S WRITING STYLE (rhythm, word choice, punctuation, how posts open and close). "
            "These are posts the founder wrote. Copy only the RHYTHM (short lines, questions, plain words), "
            "but rewrite everything as the Roota brand speaking in the third person: no 'I', no 'we're building', "
            "no personal story. Never copy the product claims in them: "
            "facts come only from the knowledge file (so no 'exact line', no 'gives you the fix', no emojis or dashes). "
            "Vary the openings; don't reuse his lines word for word:\n" + ex + "\n") if ex else ""


def _explainer_example() -> dict:
    from .narrated import DEFAULT_SCRIPT
    return DEFAULT_SCRIPT


def _next_theme() -> str:
    """Explainers alternate light / dark."""
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"i": 0, "k": 0}
    e = int(state.get("e", 0))
    state["e"] = e + 1
    STATE.write_text(json.dumps(state), encoding="utf-8")
    return ["light", "dark"][e % 2]


def _validate_script(v: dict) -> None:
    """The narrated explainer script: every beat must be speakable and short."""
    total = 0
    for k in ("hook", "problem", "cost", "reveal", "how", "product", "features", "vision"):
        beat = v.get(k)
        if not isinstance(beat, dict) or not str(beat.get("say", "")).strip():
            if k == "cost":
                continue
            raise ValueError(f"visual.{k}.say missing")
        say = re.sub(r"[`#*_]|https?://\S+", "", str(beat["say"])).strip()
        say = re.sub(r"\s*[—–]\s*", ", ", say)
        n = len(say.split())
        if n > 24:
            raise ValueError(f"visual.{k}.say is {n} words; keep it under 20")
        beat["say"] = say
        total += n
    if "roota" not in v["reveal"]["say"].lower():
        v["reveal"]["say"] = "Meet Roota. " + v["reveal"]["say"]
    if total > 150:
        raise ValueError(f"script is {total} words; keep the whole film under 130 words")
    p = v.get("product") or {}
    if isinstance(p.get("answer"), str):
        p["answer"] = p["answer"].replace("`", "")


def _validate(post: dict, fmt: str) -> None:
    for k in ("title", "linkedin_text", "instagram_caption", "visual"):
        if not post.get(k):
            raise ValueError(f"missing {k}")
    v = post["visual"]
    required = {"hook": ["headline"], "crash_fix": ["title", "trace_lines", "fix_diff", "file_ref", "root_cause"],
                "stat": ["number", "label"], "note": ["quote"], "carousel": ["slides"],
                "explainer": ["hook", "problem", "reveal", "how", "product", "features", "vision"]}[fmt]
    for k in required:
        if not v.get(k):
            raise ValueError(f"visual.{k} missing")
    if fmt == "crash_fix":
        v["culprit_index"] = max(0, min(int(v.get("culprit_index", 0)), len(v["trace_lines"]) - 1))
    if fmt == "carousel" and not (3 <= len(v["slides"]) <= 10):
        raise ValueError("carousel needs 3-10 slides")
    if fmt == "explainer":
        _validate_script(v)
    from .captions import ai_tells, clean
    for k in ("linkedin_text", "instagram_caption", "x_text"):
        if post.get(k):
            post[k] = clean(post[k])
    tells = ai_tells(" ".join(post.get(k, "") for k in ("linkedin_text", "instagram_caption", "x_text")))
    if tells:
        raise ValueError(f"captions sound AI-written (remove: {', '.join(tells)})")
    if len(post["instagram_caption"]) > 400 or len(post["linkedin_text"]) > 1200:
        raise ValueError("captions too long: keep Instagram under 200 characters and LinkedIn under 600")
    post["linkedin_text"] = post["linkedin_text"][:2900]
    x = re.sub(r"https?://\S+|\b\w+\.(dev|com|io|ai)\b", "", post.get("x_text") or "").strip()   # links cost 13x on X
    if not x:
        x = post["linkedin_text"].split("\n")[0]
    post["x_text"] = x[:270]
    post["instagram_caption"] = post["instagram_caption"][:2000]


KIND_FORMATS = {"post": ["crash_fix", "hook", "stat", "note", "carousel"],
                "reel": ["crash_fix", "hook", "note", "stat", "carousel"],
                "explainer": ["explainer"]}


def _next_pillar(fmt_override: str | None, kind_override: str | None = None) -> tuple[dict, str, str | None, str]:
    """Pick the next pillar (rotating) and the next content kind from the posting cycle in brand.yaml
    (default: post, post, reel, post, explainer)."""
    cfg = yaml.safe_load((ROOT / "content" / "pillars.yaml").read_text(encoding="utf-8"))
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"i": 0, "k": 0}
    state.setdefault("k", 0)
    pillars = cfg["pillars"]
    pillar = pillars[state["i"] % len(pillars)]
    state["i"] += 1
    cycle = (yaml.safe_load((ROOT / "brand.yaml").read_text(encoding="utf-8")).get("schedule") or {}).get(
        "cycle", ["post", "post", "reel", "post", "explainer"])
    if fmt_override == "explainer":
        kind = "explainer"
    else:
        kind = kind_override or cycle[state["k"] % len(cycle)]
        if not kind_override and not fmt_override:
            state["k"] += 1
    STATE.write_text(json.dumps(state), encoding="utf-8")
    idea = None
    if cfg.get("ideas"):
        idea = cfg["ideas"].pop(0)
        (ROOT / "content" / "pillars.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
    if fmt_override:
        fmt = fmt_override
    elif kind == "explainer":
        fmt = "explainer"
    else:
        allowed = [f for f in pillar["formats"] if f in KIND_FORMATS[kind]] or KIND_FORMATS[kind]
        fmt = random.choice(allowed)
    return pillar, fmt, idea, kind


def generate_one(fmt_override: str | None = None, topic: str | None = None, kind: str | None = None) -> Path:
    brand = load_brand()
    pillar, fmt, idea, kind = _next_pillar(fmt_override, kind)
    idea = topic or idea
    story, angle = _next_story(pillar)
    history = _history()
    story_txt = ""
    if angle:
        story_txt += f"ANGLE for this post: {angle}.\n"
    if story and pillar["id"] in ("why-not-where", "cpp-crash-education", "proven-fixes"):
        story_txt += ("CRASH STORY to use (realistic example, show it as an example): "
                      + "; ".join(f"{k}: {story[k]}" for k in ("crash", "service", "signal", "crash_fn", "bad_value", "set_in", "root_cause"))
                      + ". Write your own trace lines and fix code that fit this story.\n")
    examples = {p["format"]: p["visual"] for p in json.loads((ROOT / "examples" / "samples.json").read_text(encoding="utf-8"))}
    system = SYSTEM.format(name=brand["name"], voice=brand["voice"],
                           knowledge=(ROOT / "content" / "knowledge.md").read_text(encoding="utf-8"))
    prompt = PROMPT.format(
        pillar_name=pillar["name"], brief=pillar["brief"].strip(), fmt=fmt, schema=SCHEMAS[fmt],
        idea=f"Specific topic to write about: {idea}" if idea else "",
        example=json.dumps(_explainer_example() if fmt == "explainer" else examples.get(fmt, {}), indent=1),
        story=story_txt,
        recent="\n".join(f'- {h["title"]} | headline: {h["headline"][:70]} | opens: {h["first"][:70]}' for h in history[:25]) or "(none yet)",
        voice=_voice_block(),
    )
    last_err = None
    for _ in range(3):
        post = complete_json(system, prompt)
        post["format"] = fmt
        try:
            _validate(post, fmt)
            # second pass: brand/claims review by the same free model
            reviewed = complete_json(system, REVIEW.format(fmt=fmt, draft=json.dumps(post, ensure_ascii=False)))
            reviewed["format"] = fmt
            _validate(reviewed, fmt)
            post = reviewed
            hits = [b for b in BANNED if re.search(b, json.dumps(post), re.I)]
            if hits:
                raise ValueError(f"used banned phrasing {hits}")
            who = _personal(post)
            if who:
                raise ValueError(who)
            dup = _too_similar(post, history)
            if dup:
                raise ValueError(dup)
            break
        except ValueError as e:
            last_err = e
            prompt += f"\n\nYour previous answer was rejected: {e}. Follow the schema exactly."
    else:
        raise RuntimeError(f"LLM kept returning invalid posts: {last_err}")

    post["pillar"] = pillar["id"]
    post["kind"] = kind
    post["angle"] = angle or ""
    post["scenario"] = (story or {}).get("id", "")
    from .looks import pick_look
    post["look"] = pick_look(post)
    from .captions import pick_hashtags
    post["tags"] = pick_hashtags(post, pillar["id"])
    post["hashtags"] = post["tags"]["instagram"]
    from .captions import with_cta                       # pre-launch: every caption ends with the waitlist line
    for k, pl in (("linkedin_text", "linkedin"), ("instagram_caption", "instagram"), ("x_text", "x")):
        post[k] = with_cta(post.get(k, ""), pl)
    post["created"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    folder = QUEUE / f"{dt.datetime.now():%Y-%m-%d-%H%M%S}-{_slug(post['title'])}"   # sorts in creation order
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False), encoding="utf-8")
    if fmt == "explainer":
        post["visual"]["theme"] = _next_theme()
        post["visual"].setdefault("pipeline", "nightguard" if pillar["id"] == "proven-fixes" else "product")
        (folder / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False), encoding="utf-8")
        from .explainer import render_any_explainer
        images = render_any_explainer(post, folder)
        write_preview(folder, post, images)
        return folder
    images = render_post(post, folder)
    if kind == "reel":          # posts are images only; reels also get the motion video
        from .video import render_video
        render_video(post, folder / "video.mp4")
    write_preview(folder, post, images)
    return folder


def write_preview(folder: Path, post: dict, images: list[Path]) -> None:
    tg = post.get("tags") or {}
    tags = " ".join("#" + h for h in tg.get("instagram", post.get("hashtags", [])))
    li_tags = " ".join("#" + h for h in tg.get("linkedin", post.get("hashtags", [])))
    imgs = "\n".join(f"![]({p.name})" for p in images)
    if (folder / "video.mp4").exists():
        imgs += "\n\n🎬 **Video:** [video.mp4](video.mp4) (Reel / LinkedIn video)"
    (folder / "PREVIEW.md").write_text(
        f"# {post['title']}\n\n_pillar: {post.get('pillar')} · format: {post['format']}_\n\n{imgs}\n\n"
        f"## LinkedIn\n\n{post['linkedin_text']}\n\n{li_tags}\n\n## Instagram\n\n{post['instagram_caption']}\n\n{tags}\n\n"
        f"## X\n\n{post.get('x_text', '')}\n\n"
        "---\nEdit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.\n"
    , encoding="utf-8")
