"""Render a post's `visual` spec into branded 1080x1350 JPEG images.

HTML/CSS templates (templates/*.html.j2) are filled with the post data and
screenshotted with headless Chromium at 2x, then downsampled for crisp text.
Text that would overflow is shrunk automatically.
"""
from __future__ import annotations

import io
import re
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape
from PIL import Image
from playwright.sync_api import sync_playwright
from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, Keyword, Name, Number, Operator, Punctuation, String, Token

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1350

# ---------- jinja filters ----------

def _hl(text: str, phrase: str | None, cls: str = "hl") -> Markup:
    text = text or ""
    if phrase and phrase in text:
        a, b = text.split(phrase, 1)
        return Markup(f'{escape(a)}<span class="{cls}">{escape(phrase)}</span>{escape(b)}')
    return Markup(escape(text))


def _hl_code(text: str) -> Markup:
    """`inline code` -> <code>inline code</code> (website-style explanation text)."""
    parts = re.split(r"`([^`]+)`", text or "")
    return Markup("".join(f"<code>{escape(p)}</code>" if i % 2 else str(escape(p)) for i, p in enumerate(parts)))


def _hl_bold(text: str, phrase: str | None) -> Markup:
    text = text or ""
    if phrase and phrase in text:
        a, b = text.split(phrase, 1)
        return Markup(f"{escape(a)}<b>{escape(phrase)}</b>{escape(b)}")
    return Markup(escape(text))


_TOKEN_CLASSES = [
    (Comment.Preproc, "tk-cp"), (Comment, "tk-c"), (Keyword.Type, "tk-kt"), (Keyword, "tk-k"),
    (String, "tk-s"), (Number, "tk-m"), (Name.Function, "tk-nf"), (Name.Builtin, "tk-kt"),
    (Name.Class, "tk-kt"), (Operator, "tk-o"), (Punctuation, "tk-p"), (Name, "tk-n"),
]


def _syntax(code: str, lang: str = "cpp") -> Markup:
    try:
        lexer = get_lexer_by_name({"c++": "cpp", "rs": "rust"}.get(lang, lang))
    except Exception:
        return Markup(escape(code))
    out = []
    for tok, val in lex(code, lexer):
        val = val.rstrip("\n") if val.endswith("\n") and tok in Token.Text else val
        cls = next((c for t, c in _TOKEN_CLASSES if tok in t), None)
        out.append(f'<span class="{cls}">{escape(val)}</span>' if cls else str(escape(val)))
    return Markup("".join(out).rstrip("\n"))


def _accent_unit(num: str) -> Markup:
    """'73%' -> 73<em>%</em>, '$0' -> <em>$</em>0, '10x' -> 10<em>x</em>."""
    parts = re.split(r"([0-9][0-9.,]*)", str(num))
    html = "".join(str(escape(p)) if re.fullmatch(r"[0-9][0-9.,]*", p) else (f"<em>{escape(p)}</em>" if p else "")
                   for p in parts)
    return Markup(html)


def load_brand() -> dict:
    return yaml.safe_load((ROOT / "brand.yaml").read_text(encoding="utf-8"))


def _env() -> Environment:
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["j2", "html"]))
    env.filters.update(hl=_hl, hl_code=_hl_code, hl_bold=_hl_bold, syntax=_syntax, accent_unit=_accent_unit)
    return env


# ---------- sizing heuristics ----------

def _headline_size(text: str) -> int:
    n = len(text or "")
    for limit, size in [(24, 180), (40, 150), (60, 132), (85, 118), (115, 100)]:
        if n <= limit:
            return size
    return 88


def _base_ctx(brand: dict, v: dict, scale: float) -> dict:
    logo = brand.get("logo_path")
    return dict(
        brand=brand, c=brand["colors"], f=brand["fonts"], v=v,
        fonts=(ROOT / "assets" / "fonts").as_uri(),
        logo=(ROOT / logo).as_uri() if logo else None,
        code_size=int(24 * min(1, scale + 0.08)),
    )


def _pages(post: dict, brand: dict, scale: float) -> list[tuple[str, dict]]:
    """Return [(template_name, context), ...] - one entry per image."""
    fmt, v = post["format"], post["visual"]
    look = post.get("look") or {}
    ctx = {**_base_ctx(brand, v, scale), "look": look}
    k = 0.8 if look.get("type") == "editorial" else 1.0       # sentence-case sans runs much wider than condensed caps
    s = lambda x, kk=1.0: int(x * scale * kk)
    if fmt == "hook":
        return [("hook.html.j2", {**ctx, "pill": v.get("pill"), "headline_size": s(_headline_size(v["headline"]), k)})]
    if fmt == "crash_fix":
        return [("crash_fix.html.j2", {**ctx, "pill": v.get("pill"), "title_size": s(min(112, _headline_size(v["title"])), k)})]
    if fmt == "stat":
        n = len(str(v["number"]))
        return [("stat.html.j2", {**ctx, "pill": v.get("pill"), "number_size": s(400 if n <= 4 else 300 if n <= 6 else 220)})]
    if fmt == "note":
        q = len(v["quote"])
        return [("note.html.j2", {**ctx, "pill": v.get("pill"), "quote_size": s(104 if q < 90 else 86 if q < 150 else 70, k * 1.15 if k < 1 else 1)})]
    if fmt == "carousel":
        slides = v["slides"]
        out = []
        for i, sl in enumerate(slides, 1):
            out.append(("slide.html.j2", {
                **ctx, "s": sl, "page": f"{i:02d} / {len(slides):02d}", "pill": v.get("pill"),
                "headline_size": s(_headline_size(sl.get("headline", "")), k),
                "title_size": s(118 if len(sl.get("title", "")) < 30 else 96, k),
            }))
        return out
    raise ValueError(f"Unknown format: {fmt}")


_FIT_JS = """() => {
  const bottom = document.querySelector('.bottom').getBoundingClientRect().bottom;
  const wide = [...document.querySelectorAll('.ln, h1, h2, .q, .num')].some(e => e.scrollWidth > e.clientWidth + 2);
  return {fits: bottom <= 1350 - 60 && !wide};
}"""


def render_post(post: dict, out_dir: Path) -> list[Path]:
    """Render all images for a post into out_dir. Returns the JPEG paths."""
    brand = load_brand()
    env = _env()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    n_pages = len(_pages(post, brand, 1.0))
    paths: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        for idx in range(n_pages):
            for scale in (1.0, 0.92, 0.85, 0.78, 0.7, 0.62, 0.55):
                tpl, ctx = _pages(post, brand, scale)[idx]
                html_path = out_dir / f".render_{idx}.html"
                html_path.write_text(env.get_template(tpl).render(**ctx), encoding="utf-8")
                page.goto(html_path.as_uri())
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(150)
                if page.evaluate(_FIT_JS)["fits"]:
                    break
            png = page.screenshot(clip={"x": 0, "y": 0, "width": W, "height": H})
            html_path.unlink(missing_ok=True)
            img = Image.open(io.BytesIO(png)).convert("RGB").resize((W, H), Image.LANCZOS)
            dest = out_dir / (f"slide_{idx + 1:02d}.jpg" if n_pages > 1 else "image.jpg")
            img.save(dest, "JPEG", quality=93, subsampling=0, optimize=True)
            paths.append(dest)
        browser.close()
    return paths


if __name__ == "__main__":  # python -m roota_social.render queue/<id>/post.json
    import json, sys
    pth = Path(sys.argv[1])
    print(render_post(json.loads(pth.read_text(encoding="utf-8")), pth.parent))
