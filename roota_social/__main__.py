"""CLI:  python -m roota_social <command>

  generate [--count N] [--format hook|crash_fix|stat|note|carousel|explainer] [--topic "..."]
  explainer [--style narrated|studio|dark] [--theme light|dark] [--aspect 9:16|16:9] [--preview]   render an explainer
  rerender <queue/folder>        re-draw images (and video) after you edit post.json
  video <folder> [--preview]     render just the video (--preview: 4 stills, fast)
  rescore <folder> [--music F]   swap the soundtrack of an existing video in seconds
  samples                        render examples/samples.json to examples/rendered/
  publish [--dry-run]            post the oldest queued item
  refresh-instagram-token        print a fresh 60-day Instagram token
"""
import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(prog="roota_social")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--count", type=int, default=1)
    g.add_argument("--format", choices=["hook", "crash_fix", "stat", "note", "carousel", "explainer"])
    g.add_argument("--topic")
    g.add_argument("--kind", choices=["post", "reel", "explainer"], help="override the posting cycle")
    r = sub.add_parser("rerender")
    r.add_argument("folder")
    vp = sub.add_parser("video")
    vp.add_argument("folder")
    vp.add_argument("--preview", action="store_true")
    rs = sub.add_parser("rescore")
    rs.add_argument("folder")
    rs.add_argument("--music")
    sub.add_parser("samples")
    p = sub.add_parser("publish")
    p.add_argument("--dry-run", action="store_true")
    ex = sub.add_parser("explainer")
    ex.add_argument("--pipeline", choices=["product", "nightguard"], default="product")
    ex.add_argument("--preview", action="store_true")
    ex.add_argument("--no-motion-blur", action="store_true")
    ex.add_argument("--style", choices=["narrated", "studio", "dark"], default="narrated")
    ex.add_argument("--theme", choices=["light", "dark"], default="dark")
    ex.add_argument("--title", default="", help="narrated: a different title gives a different random scene mix")
    ex.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16")
    sub.add_parser("refresh-instagram-token")
    ls = sub.add_parser("lessons", help="teaching channel: tick | draft | review | render | publish")
    ls.add_argument("action", choices=["tick", "draft", "review", "render", "publish", "remix"])
    ls.add_argument("--topic", default=None)
    ls.add_argument("--issue", type=int, default=0)
    ls.add_argument("--do", choices=["approve", "redo"], default="approve")
    ls.add_argument("--folder", default=None)
    a = ap.parse_args()

    if a.cmd == "lessons":
        from . import learn_generate as L
        if a.action == "tick":
            L.tick(topic=a.topic)
        elif a.action == "draft":
            print(L.draft(a.topic))
        elif a.action == "review":
            r = L.review(a.issue, a.do)
            if a.do == "approve" and r:
                L.render_approved(limit=1)
        elif a.action == "render":
            if a.folder:
                from .learn import render_all
                import json as _j
                print(render_all(_j.loads((Path(a.folder) / "lesson.json").read_text(encoding="utf-8")), Path(a.folder)))
            else:
                L.render_approved()
        elif a.action == "publish":
            L.publish_today()
        elif a.action == "remix":
            from .learn import remix
            import json as _j
            print(remix(_j.loads((Path(a.folder) / "lesson.json").read_text(encoding="utf-8")), Path(a.folder)))
        return

    if a.cmd == "generate":
        from .generate import generate_one
        made, failed = 0, 0
        for _ in range(a.count + 3):                     # a few spare tries if a post gets rejected
            if made >= a.count:
                break
            try:
                print("Created", generate_one(a.format, a.topic, a.kind))
                made += 1
            except Exception as e:                       # one bad draft must not stop the whole week
                failed += 1
                print("Skipped one post:", e)
        if made == 0:
            raise SystemExit(f"No posts created ({failed} failed)")
    elif a.cmd == "rerender":
        from .generate import write_preview
        from .render import render_post
        folder = Path(a.folder)
        for old in [*folder.glob("slide_*.jpg"), *folder.glob("image.jpg")]:
            old.unlink()
        post = json.loads((folder / "post.json").read_text(encoding="utf-8"))
        if post.get("format") == "explainer":
            from .explainer import render_any_explainer
            imgs = render_any_explainer(post, folder)
            write_preview(folder, post, imgs)
            print("Re-rendered", folder)
            return
        imgs = render_post(post, folder)
        from .video import render_video
        if post.get("kind", "reel") == "reel":
            render_video(post, folder / "video.mp4")
        write_preview(folder, post, imgs)
        print("Re-rendered", folder)
    elif a.cmd == "video":
        from .video import render_video, scenes_for
        from .render import load_brand
        folder = Path(a.folder)
        post = json.loads((folder / "post.json").read_text(encoding="utf-8"))
        if a.preview:
            total = sum(s["dur"] for s in scenes_for(post, load_brand()))
            render_video(post, folder / "preview.mp4", [round(total * x, 2) for x in (.12, .4, .65, .92)])
            print("Preview stills written to", folder)
        else:
            print(render_video(post, folder / "video.mp4"))
    elif a.cmd == "samples":
        from .render import ROOT, render_post
        from .video import render_video
        for post in json.loads((ROOT / "examples" / "samples.json").read_text(encoding="utf-8")):
            out = ROOT / "examples" / "rendered" / post["id"]
            print(render_post(post, out), render_video(post, out / "video.mp4"))
    elif a.cmd == "rescore":
        from .video import rescore
        folder = Path(a.folder)
        print(rescore(json.loads((folder / "post.json").read_text(encoding="utf-8")), folder / "video.mp4", a.music))
    elif a.cmd == "publish":
        from .publish import publish_next
        print("Done:", publish_next(a.dry_run))
    elif a.cmd == "explainer":
        from .explainer import render_explainer, render_studio
        from .render import ROOT
        post = {"title": f"Roota {a.pipeline} explainer", "format": "explainer",
                "visual": {"pill": "Night Guard" if a.pipeline == "nightguard" else "How it works", "pipeline": a.pipeline}}
        if a.style == "narrated":
            from .narrated import render_narrated, plan
            post = {"title": a.title or f"Roota explainer {a.theme}", "format": "explainer", "visual": {"theme": a.theme}}
            folder = ROOT / "examples" / "rendered" / f"narrated-{a.theme}"
            if a.preview:
                sp = plan(post, folder)
                pv = [round(b["s"] + min(b["d"] * .45, 1.8), 2) for b in sp["beats"]]
                print(render_narrated(post, folder, a.aspect, preview=pv, out_name="preview.mp4"))
            else:
                print(render_narrated(post, folder, a.aspect, motion_blur=not a.no_motion_blur))
            return
        if a.style == "studio":
            out = ROOT / "examples" / "rendered" / "studio-explainer" / f"video_{a.aspect.replace(':', 'x')}.mp4"
            pv = [1.8, 6.0, 12.5, 17.6, 24.5, 28.5, 33.0, 44.0] if a.preview else None
            print(render_studio(post, out, aspect=a.aspect, preview=pv, motion_blur=not a.no_motion_blur))
            return
        out = ROOT / "examples" / "rendered" / f"explainer-{a.pipeline}" / "video.mp4"
        if a.preview:
            print(render_explainer(post, out, preview=[2.6, 7.9, 12.9, 17.5, 23.0, 31.5, 37.2, 42.0]))
        else:
            print(render_explainer(post, out, motion_blur=not a.no_motion_blur))
    elif a.cmd == "refresh-instagram-token":
        from .instagram import Instagram
        print(Instagram().refresh_token())


if __name__ == "__main__":
    main()
