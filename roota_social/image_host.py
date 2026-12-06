"""Instagram downloads images from a public URL. Two free options:

1. github (default): images are already committed to this repo, so if the repo is PUBLIC
   we use raw.githubusercontent.com URLs. Only marketing images live here, so public is fine.
2. cloudinary: for a private repo. Free account, create an *unsigned* upload preset and set
   CLOUDINARY_CLOUD_NAME + CLOUDINARY_UPLOAD_PRESET.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import requests

from .render import ROOT


def public_urls(paths: list[Path]) -> list[str]:
    host = (os.getenv("IMAGE_HOST") or "github")
    if host == "cloudinary":
        cloud, preset = os.environ["CLOUDINARY_CLOUD_NAME"], os.environ["CLOUDINARY_UPLOAD_PRESET"]
        urls = []
        for p in paths:
            r = requests.post(f"https://api.cloudinary.com/v1_1/{cloud}/auto/upload",
                              files={"file": p.open("rb")}, data={"upload_preset": preset}, timeout=120)
            r.raise_for_status()
            urls.append(r.json()["secure_url"])
        return urls

    repo = os.environ["GITHUB_REPOSITORY"]  # set automatically in GitHub Actions, e.g. abdullah/roota-social
    sha = os.getenv("GITHUB_SHA") or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    urls = [f"https://raw.githubusercontent.com/{repo}/{sha}/{p.resolve().relative_to(ROOT).as_posix()}" for p in paths]
    for u in urls:  # fail early with a clear message if the repo is private
        if requests.head(u, timeout=30).status_code != 200:
            raise RuntimeError(f"Image not publicly reachable: {u}\nMake the repo public or set IMAGE_HOST=cloudinary.")
    return urls