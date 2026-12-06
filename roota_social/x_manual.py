"""Manual posting (free): for every platform that isn't connected for automatic posting (by default X,
and Instagram when INSTAGRAM_ACCESS_TOKEN isn't set), open one GitHub issue "Today's post" with the
caption ready to copy and download links for the image(s) or video.
GitHub emails you (and notifies the mobile app); post it yourself, then close the issue.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

from .render import ROOT

NAMES = {"instagram": "Instagram", "x": "X", "linkedin": "LinkedIn"}


def _kind(post: dict) -> str:
    return post.get("kind") or ("explainer" if post.get("format") == "explainer" else "post")


def _media(folder: Path, post: dict, platform: str = "x") -> list[Path]:
    images = sorted(folder.glob("slide_*.jpg")) or [folder / "image.jpg"]
    if _kind(post) in ("reel", "explainer"):
        if platform == "x":
            wide = folder / "video_16x9.mp4"        # landscape cut suits X best
            return [wide if wide.exists() else folder / "video.mp4"]
        return [folder / "video.mp4"]               # vertical 9:16 for Instagram Reels
    return images[:4] if platform == "x" else images[:10]   # X allows 4 images, Instagram 10


def _text(post: dict, platform: str) -> str:
    tg = post.get("tags") or {}
    if platform == "x":
        from .captions import with_x_tags
        return with_x_tags(post.get("x_text") or post["linkedin_text"].split("\n")[0][:250], tg.get("x", [])[:1])
    tags = (tg.get("instagram") or post.get("hashtags") or [])[:5]     # Instagram hard limit: 5
    cap = post.get("instagram_caption", "").strip()
    return cap + ("\n\n" + " ".join("#" + h for h in tags) if tags else "")


def _section(n: int, folder: Path, post: dict, platform: str, repo: str, branch: str) -> str:
    rel = folder.resolve().relative_to(ROOT).as_posix()
    files = _media(folder, post, platform)
    what = "video" if files and files[0].suffix == ".mp4" else ("images" if len(files) > 1 else "image")
    links = "\n".join(
        f"- [{p.name}](https://github.com/{repo}/raw/{branch}/{rel}/{p.name})  ·  "
        f"[preview](https://github.com/{repo}/blob/{branch}/{rel}/{p.name})" for p in files)
    text = _text(post, platform)
    count = f"{len(text)}/280 characters" if platform == "x" else "caption + hashtags"
    if platform == "instagram":
        how = ("Instagram app → **+** → **Reel** → pick the video → paste the caption → Share."
               if what == "video" else
               "Instagram app → **+** → **Post** → pick the " + ("images in order (slide_01 first)" if what == "images"
                                                                else "image") + " → paste the caption → Share.")
    else:
        how = f"New post → paste the text → attach the {what} → Post."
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
    platforms = platforms or ["x"]
    names = " + ".join(NAMES[p] for p in platforms)
    title = f"Today's {names} post: {post.get('title', folder.name)}"[:250]
    sections = "\n".join(_section(i + 1, folder, post, p, repo, branch) for i, p in enumerate(platforms))
    done = ", ".join(NAMES.get(a, a) for a in (auto or [])) or "nothing else"
    body = f"""**Post this yourself on {names} (free).** Then close this issue.

On your phone: tap a download link, save the file, then open the app.

{sections}
<sub>Kind: {_kind(post)} · format: {post.get('format')} · posted automatically to: {done}.
Links work once today's publish run has pushed (a few seconds after this issue opens).</sub>
"""
    return title, body


def open_issue(folder: Path, platforms: list[str] | None = None, auto: list[str] | None = None) -> str | None:
    """Open the reminder issue. Needs GITHUB_REPOSITORY + a token (both set in GitHub Actions)."""
    platforms = platforms or ["x"]
    repo, token = os.getenv("GITHUB_REPOSITORY"), os.getenv("ISSUE_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not (repo and token):
        print("  manual: no GitHub token here, skipping the reminder issue")
        return None
    post = json.loads((Path(folder) / "post.json").read_text(encoding="utf-8"))
    title, body = issue_body(Path(folder), post, repo, os.getenv("GITHUB_REF_NAME") or "main", platforms, auto)
    labels = [f"{p}-post" for p in platforms]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    for lb in labels:                                                     # ok if they already exist
        requests.post(f"https://api.github.com/repos/{repo}/labels", headers=h, timeout=30,
                      json={"name": lb, "color": "34E28A", "description": "Post this manually"})
    r = requests.post(f"https://api.github.com/repos/{repo}/issues", headers=h, timeout=30,
                      json={"title": title, "body": body, "labels": labels})
    if r.status_code >= 300:
        print(f"  manual: could not open issue {r.status_code}: {r.text[:200]}")
        return None
    url = r.json()["html_url"]
    print(f"  manual ({', '.join(platforms)}): reminder issue opened ✓ {url}")
    return url