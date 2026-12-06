"""Publish the oldest approved post in queue/ to every platform that has a token configured,
then move it to published/. Safe to re-run: each platform's result is recorded in post.json,
so a failure on Instagram won't cause a duplicate LinkedIn post on retry."""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from .render import ROOT, load_brand

QUEUE, PUBLISHED = ROOT / "queue", ROOT / "published"


def _images(folder: Path) -> list[Path]:
    return sorted(folder.glob("slide_*.jpg")) or [folder / "image.jpg"]


def next_post() -> Path | None:
    folders = sorted(p.parent for p in QUEUE.glob("*/post.json"))
    return folders[0] if folders else None


def publish_next(dry_run: bool = False) -> Path | None:
    folder = next_post()
    if not folder:
        print("Queue is empty: nothing to publish.")
        return None
    post = json.loads((folder / "post.json").read_text(encoding="utf-8"))
    done = post.setdefault("published", {})
    images = _images(folder)
    video = folder / "video.mp4"
    wide = folder / "video_16x9.mp4"        # landscape explainer for LinkedIn and X
    vcfg = load_brand().get("video") or {}
    kind = post.get("kind") or ("explainer" if post.get("format") == "explainer" else "reel" if video.exists() else "post")
    use_video = {pl: video.exists() and kind in ("reel", "explainer") for pl in ("linkedin", "instagram", "x")}
    print(f"Publishing {folder.name} ({len(images)} image(s){', video' if video.exists() else ''})")

    # Manual by default (you post from the daily GitHub issue). A platform is automatic only when its
    # repo variable <PLATFORM>_MODE is "auto" AND its token secret is set.
    plat = (("linkedin", "LINKEDIN_ACCESS_TOKEN", "LINKEDIN_MODE"), ("instagram", "INSTAGRAM_ACCESS_TOKEN", "INSTAGRAM_MODE"),
            ("x", "X_REFRESH_TOKEN", "X_MODE"))
    targets = [p for p, env, mode in plat if os.getenv(env) and (os.getenv(mode) or "manual").lower() == "auto"]
    manual = [p for p, _, _ in plat if p not in targets]
    from .captions import with_cta                       # pre-launch: waitlist line (also fixes older queued posts)
    post["linkedin_text"] = with_cta(post.get("linkedin_text", ""), "linkedin")
    post["instagram_caption"] = with_cta(post.get("instagram_caption", ""), "instagram")
    x_auto_text = with_cta(post.get("x_text") or post["linkedin_text"].split("\n")[0][:200], "x", link=False)

    tg = post.get("tags") or {}
    tags = {pl: tg.get(pl, post.get("hashtags", [])) for pl in ("linkedin", "instagram", "x")}
    tags["instagram"] = tags["instagram"][:5]
    errors = []
    for platform in targets:
        if platform in done:
            print(f"  {platform}: already posted ({done[platform]}), skipping")
            continue
        if dry_run:
            print(f"  [dry-run] would post {'video' if use_video[platform] else 'image(s)'} to {platform}")
            continue
        try:
            if platform == "x":
                from .x import X
                from .captions import with_x_tags
                text = with_x_tags(x_auto_text, tags["x"][:1])          # no link: links cost more on the X API
                done[platform] = X().post(text, [wide if wide.exists() else video] if use_video[platform] else images)
            elif platform == "linkedin":
                from .linkedin import LinkedIn
                done[platform] = LinkedIn().post(post["linkedin_text"], tags["linkedin"], images,
                                                 post.get("alt_text", ""),
                                                 (wide if wide.exists() else video) if use_video[platform] else None,
                                                 post.get("title", ""))
            else:
                from .image_host import public_urls
                from .instagram import Instagram
                ig = Instagram()
                if use_video[platform]:
                    vurl, cover = public_urls([video, images[0]])
                    done[platform] = ig.post_reel(post["instagram_caption"], tags["instagram"], vurl, cover)
                else:
                    done[platform] = ig.post(post["instagram_caption"], tags["instagram"],
                                             public_urls(images), post.get("alt_text", ""))
            print(f"  {platform}: posted ✓ {done[platform]}")
        except Exception as e:
            errors.append(f"{platform}: {e}")
            print(f"  {platform}: FAILED: {e}")
        (folder / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False), encoding="utf-8")

    if dry_run:
        if manual:
            print(f"  [dry-run] would open a 'Today's post' issue for: {', '.join(manual)}")
        return folder
    if errors:
        raise SystemExit("Some platforms failed; post stays in queue for retry.\n" + "\n".join(errors))
    PUBLISHED.mkdir(exist_ok=True)
    dest = PUBLISHED / folder.name
    shutil.move(str(folder), dest)
    if manual:
        from .x_manual import open_issue      # free: you post these yourself from one GitHub issue
        open_issue(dest, manual, targets)
    return dest
