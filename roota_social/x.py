"""Post to X (Twitter) with the v2 API: chunked media upload + POST /2/tweets.

Auth: OAuth 2.0 user context (PKCE) with a refresh token. X rotates the refresh token on every
refresh, so the new one is saved back into the GitHub secret (needs GH_PAT, like the IG refresh).
Cost (pay-per-use, Dec 2026): about $0.015 per post without a link, $0.20 with a link, so the
generator keeps links out of X posts.
"""
from __future__ import annotations

import base64
import os
import subprocess
import time
from pathlib import Path

import requests

API = "https://api.x.com/2"
CHUNK = 4 * 1024 * 1024


def refresh_access_token() -> str:
    cid, secret, rt = os.environ["X_CLIENT_ID"], (os.getenv("X_CLIENT_SECRET") or ""), os.environ["X_REFRESH_TOKEN"]
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {"grant_type": "refresh_token", "refresh_token": rt, "client_id": cid}
    if secret:   # confidential client: HTTP basic auth
        headers["Authorization"] = "Basic " + base64.b64encode(f"{cid}:{secret}".encode()).decode()
    r = requests.post(f"{API}/oauth2/token", data=data, headers=headers, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"X token refresh failed {r.status_code}: {r.text[:300]}. Re-run scripts/x_auth.py.")
    tok = r.json()
    new_rt = tok.get("refresh_token")
    if new_rt and new_rt != rt:
        os.environ["X_REFRESH_TOKEN"] = new_rt
        _store_secret("X_REFRESH_TOKEN", new_rt)
    return tok["access_token"]


def _store_secret(name: str, value: str) -> None:
    """Save the rotated refresh token so tomorrow's run can use it (GitHub Actions + GH_PAT)."""
    repo = os.getenv("GITHUB_REPOSITORY")
    if not (repo and os.getenv("GH_TOKEN")):
        print(f"  ! New {name} could not be saved (set GH_PAT). Next run will need scripts/x_auth.py again.")
        return
    subprocess.run(["gh", "secret", "set", name, "--body", value, "--repo", repo], check=True,
                   stdout=subprocess.DEVNULL)


class X:
    def __init__(self) -> None:
        self.token = os.getenv("X_ACCESS_TOKEN") or refresh_access_token()
        self.h = {"Authorization": f"Bearer {self.token}"}

    def upload(self, path: Path) -> str:
        data = path.read_bytes()
        video = path.suffix.lower() == ".mp4"
        init = requests.post(f"{API}/media/upload/initialize", headers=self.h, timeout=30, json={
            "media_type": "video/mp4" if video else "image/jpeg", "total_bytes": len(data),
            "media_category": "tweet_video" if video else "tweet_image"})
        if init.status_code >= 300:
            raise RuntimeError(f"X media init failed {init.status_code}: {init.text[:300]}")
        mid = init.json()["data"]["id"]
        for i in range(0, len(data), CHUNK):
            ap = requests.post(f"{API}/media/upload/{mid}/append", headers=self.h, timeout=120,
                               data={"segment_index": str(i // CHUNK)}, files={"media": data[i:i + CHUNK]})
            if ap.status_code >= 300:
                raise RuntimeError(f"X media append failed {ap.status_code}: {ap.text[:300]}")
        fin = requests.post(f"{API}/media/upload/{mid}/finalize", headers=self.h, timeout=60)
        if fin.status_code >= 300:
            raise RuntimeError(f"X media finalize failed {fin.status_code}: {fin.text[:300]}")
        info = fin.json().get("data", {}).get("processing_info")
        while info and info.get("state") in ("pending", "in_progress"):
            time.sleep(info.get("check_after_secs", 3))
            st = requests.get(f"{API}/media/upload", headers=self.h, timeout=30,
                              params={"command": "STATUS", "media_id": mid})
            info = st.json().get("data", {}).get("processing_info")
        if info and info.get("state") == "failed":
            raise RuntimeError(f"X could not process {path.name}: {info}")
        return mid

    def post(self, text: str, media: list[Path]) -> str:
        ids = [self.upload(p) for p in media[:4]]   # X allows 4 images or 1 video
        body = {"text": text[:280]}
        if ids:
            body["media"] = {"media_ids": ids}
        r = requests.post(f"{API}/tweets", headers={**self.h, "Content-Type": "application/json"}, json=body, timeout=30)
        if r.status_code >= 300:
            raise RuntimeError(f"X post failed {r.status_code}: {r.text[:400]}")
        return r.json()["data"]["id"]