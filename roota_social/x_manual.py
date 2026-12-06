"""Manual posting (free, no API approvals): every platform not set to automatic gets one GitHub issue a day,
"Today's post", with the caption ready to copy and download links for the image(s) or video.
GitHub emails you (and notifies the mobile app); post it yourself, then close the issue.

Default: LinkedIn (Roota page), Instagram and X are all manual. Set a repo variable LINKEDIN_MODE / INSTAGRAM_MODE /
X_MODE to "auto" (plus that platform's token) to let the agent post there by itself.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

from .render import ROOT

NAMES = {"linkedin": "LinkedIn", "instagram": "Instagram", "x": "X"}
ORDER = ["linkedin", "instagram", "x"]


def _kind(post: dict) -> str:
    return post.get("kind") or ("explainer" if post.get("format") == "explainer" else "post")


def _media(folder: Path, post: dict, platform: str = "x") -> list[Path]:
    images = sorted(folder.glob("slide_*.jpg")) or [folder / "image.jpg"]
    if _kind(post) in ("reel", "explainer"):
        wide = folder / "video_16x9.mp4"
        if platform in ("x", "linkedin") and wide.exists():
            return [wide]                            # landscape cut suits LinkedIn and X
        return [folder / "video.mp4"]                # vertical 9:16 (Instagram Reels)
    return images[: {"x": 4, "instagram": 10, "linkedin": 20}[platform]]


def caption(post: dict, platform: str) -> str:
    """Final text to paste: caption + waitlist line + hashtags."""
    from .captions import with_cta, with_x_tags
    tg = post.get("tags") or {}
    if platform == "x":
        base = with_cta(post.get("x_text") or post["linkedin_text"].split("\n")[0][:200], "x")
        return with_x_tags(base, tg.get("x", [])[:1])
    if platform == "instagram":
        tags = (tg.get("instagram") or post.get("hashtags") or [])[:5]          # Instagram hard limit: 5
        text = with_cta(post.get("instagram_caption", ""), "instagram")
    else:
        tags = (tg.get("linkedin") or post.get("hashtags") or [])[:5]
        text = with_cta(post.get("linkedin_text", ""), "linkedin")
    return text + ("\n\n" + " ".join("#" + h for h in tags) if tags else "")


HOW = {
    "linkedin": "Post it **as the Roota AI page**: on your phone tap your photo → switch to **Roota AI** "
                "(on desktop open the page → **Create** → **Start a post**) → attach the {what} → paste the text → Post. "
                "Optional: repost it from your own profile for more reach.",
    "instagram": "Instagram app → **+** → **{ig}** → pick the {what} → paste the caption → Share.",
    "x": "X → new post → paste the text → attach the {what} → Post.",
}


def _section(n: int, folder: Path, post: dict, platform: str, repo: str, branch: str) -> str:
    rel = folder.resolve().relative_to(ROOT).as_posix()
    files = _media(folder, post, platform)
    what = "video" if files and files[0].suffix == ".mp4" else ("images (slide_01 first)" if len(files) > 1 else "image")
    links = "\n".join(
        f"- [{p.name}](https://github.com/{repo}/raw/{branch}/{rel}/{p.name})  ·  "
        f"[preview](https://github.com/{repo}/blob/{branch}/{rel}/{p.name})" for p in files)
    text = caption(post, platform)
    count = f"{len(text)}/280 characters" if platform == "x" else f"{len(text)} characters"
    how = HOW[platform].format(what=what, ig="Reel" if what == "video" else "Post")
    return f"""## {n}. {NAMES[platform]}
**Copy** ({count})
```
{text}
```
**Download the {what}**
{links}

{how}
"""


def issue_body(folder: Path, post: dict, repo: str, branch: str = "main",
               platforms: list[str] | None = None, auto: list[str] | None = None) -> tuple[str, str]:
    platforms = [p for p in ORDER if p in (platforms or ORDER)]
    title = f"Today's post: {post.get('title', folder.name)}"[:250]
    sections = "\n".join(_section(i + 1, folder, post, p, repo, branch) for i, p in enumerate(platforms))
    done = ", ".join(NAMES.get(a, a) for a in (auto or [])) or "nothing (all manual)"
    body = f"""**Post this on {", ".join(NAMES[p] for p in platforms)}.** Then close this issue.

On your phone: tap a download link, save the file, then open the app. Every caption already ends with the waitlist line.

{sections}
<sub>Kind: {_kind(post)} · format: {post.get('format')} · posted automatically to: {done}.
Links work once today's publish run has pushed (a few seconds after this issue opens).</sub>
"""
    return title, body


def open_issue(folder: Path, platforms: list[str] | None = None, auto: list[str] | None = None) -> str | None:
    """Open the reminder issue. Needs GITHUB_REPOSITORY + a token (both set in GitHub Actions)."""
    platforms = [p for p in ORDER if p in (platforms or ORDER)]
    repo, token = os.getenv("GITHUB_REPOSITORY"), os.getenv("ISSUE_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not (repo and token):
        print("  manual: no GitHub token here, skipping the reminder issue")
        return None
    post = json.loads((Path(folder) / "post.json").read_text(encoding="utf-8"))
    title, body = issue_body(Path(folder), post, repo, os.getenv("GITHUB_REF_NAME") or "main", platforms, auto)
    labels = ["todays-post"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    requests.post(f"https://api.github.com/repos/{repo}/labels", headers=h, timeout=30,   # ok if it exists
                  json={"name": "todays-post", "color": "34E28A", "description": "Post this manually today"})
    r = requests.post(f"https://api.github.com/repos/{repo}/issues", headers=h, timeout=30,
                      json={"title": title, "body": body, "labels": labels})
    if r.status_code >= 300:
        print(f"  manual: could not open issue {r.status_code}: {r.text[:200]}")
        return None
    url = r.json()["html_url"]
    print(f"  manual ({', '.join(platforms)}): 'Today's post' issue opened ✓ {url}")
    return url
