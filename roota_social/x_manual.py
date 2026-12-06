"""Manual X posting (free): after each day's post goes out on LinkedIn/Instagram, open a GitHub issue
"Today's X post" with the text ready to copy and download links for the image/video.
GitHub emails you (and notifies the mobile app); post it on X yourself, then close the issue.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

from .render import ROOT


def _media(folder: Path, post: dict) -> list[Path]:
    kind = post.get("kind") or ("explainer" if post.get("format") == "explainer" else "post")
    if kind in ("reel", "explainer"):
        wide = folder / "video_16x9.mp4"            # landscape cut suits X best
        return [wide if wide.exists() else folder / "video.mp4"]
    return (sorted(folder.glob("slide_*.jpg")) or [folder / "image.jpg"])[:4]   # X allows up to 4 images


def issue_body(folder: Path, post: dict, repo: str, branch: str = "main") -> tuple[str, str]:
    from .captions import with_x_tags
    tg = (post.get("tags") or {}).get("x", [])[:1]
    text = with_x_tags(post.get("x_text") or post["linkedin_text"].split("\n")[0][:250], tg)
    rel = folder.resolve().relative_to(ROOT).as_posix()
    files = _media(folder, post)
    links = "\n".join(
        f"- [{p.name}](https://github.com/{repo}/raw/{branch}/{rel}/{p.name})  ·  [preview](https://github.com/{repo}/blob/{branch}/{rel}/{p.name})"
        for p in files)
    what = "video" if files and files[0].suffix == ".mp4" else ("images" if len(files) > 1 else "image")
    title = f"Today's X post: {post.get('title', folder.name)}"[:250]
    body = f"""**Post this on X yourself (free).** Then close this issue.

### 1. Copy the text ({len(text)}/280 characters)
```
{text}
```

### 2. Download the {what}
{links}

### 3. On X
New post → paste the text → attach the {what} → Post.

<sub>Kind: {post.get('kind', '?')} · format: {post.get('format')} · already posted to LinkedIn and Instagram automatically.
Links work once today's publish run has pushed (a few seconds after this issue opens).</sub>
"""
    return title, body


def open_issue(folder: Path) -> str | None:
    """Open the reminder issue. Needs GITHUB_REPOSITORY + GITHUB_TOKEN (both set in GitHub Actions)."""
    repo, token = os.getenv("GITHUB_REPOSITORY"), os.getenv("ISSUE_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not (repo and token):
        print("  x (manual): no GitHub token here, skipping the reminder issue")
        return None
    post = json.loads((Path(folder) / "post.json").read_text(encoding="utf-8"))
    title, body = issue_body(Path(folder), post, repo, os.getenv("GITHUB_REF_NAME") or "main")
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    requests.post(f"https://api.github.com/repos/{repo}/labels", headers=h, timeout=30,
                  json={"name": "x-post", "color": "34E28A", "description": "Post this on X manually"})  # ok if it exists
    r = requests.post(f"https://api.github.com/repos/{repo}/issues", headers=h, timeout=30,
                      json={"title": title, "body": body, "labels": ["x-post"]})
    if r.status_code >= 300:
        print(f"  x (manual): could not open issue {r.status_code}: {r.text[:200]}")
        return None
    url = r.json()["html_url"]
    print(f"  x (manual): reminder issue opened ✓ {url}")
    return url
