"""Post to an Instagram Business/Creator account via the Instagram API with Instagram Login
(no Facebook Page needed). Images must be reachable at a public URL (see image_host.py)."""
from __future__ import annotations

import os
import time

import requests

GRAPH = "https://graph.instagram.com"


class Instagram:
    def __init__(self) -> None:
        self.token = os.environ["INSTAGRAM_ACCESS_TOKEN"]
        self.version = (os.getenv("INSTAGRAM_API_VERSION") or "v23.0")
        self.base = f"{GRAPH}/{self.version}"
        self.user_id = os.getenv("INSTAGRAM_USER_ID") or self._me()

    def _call(self, method: str, path: str, **params) -> dict:
        params["access_token"] = self.token
        r = requests.request(method, f"{self.base}/{path}", params=params, timeout=60)
        if r.status_code >= 300:
            raise RuntimeError(f"Instagram {path} failed {r.status_code}: {r.text[:500]}")
        return r.json()

    def _me(self) -> str:
        return self._call("GET", "me", fields="user_id,username")["user_id"]

    def _wait(self, container_id: str, timeout: int = 180) -> None:
        end = time.time() + timeout
        while time.time() < end:
            status = self._call("GET", container_id, fields="status_code").get("status_code")
            if status == "FINISHED":
                return
            if status in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram container {container_id} status {status}")
            time.sleep(4)
        raise TimeoutError("Instagram container never finished processing")

    def post(self, caption: str, hashtags: list[str], image_urls: list[str], alt: str = "") -> str:
        caption = caption.strip()
        if hashtags:
            caption += "\n\n" + " ".join("#" + h for h in hashtags[:5])   # Instagram hard limit: 5
        if len(image_urls) == 1:
            cid = self._call("POST", f"{self.user_id}/media", image_url=image_urls[0], caption=caption,
                             alt_text=alt[:1000])["id"]
        else:
            children = [self._call("POST", f"{self.user_id}/media", image_url=u, is_carousel_item="true",
                                   alt_text=alt[:1000])["id"] for u in image_urls[:10]]
            for c in children:
                self._wait(c)
            cid = self._call("POST", f"{self.user_id}/media", media_type="CAROUSEL",
                             children=",".join(children), caption=caption)["id"]
        self._wait(cid)
        return self._call("POST", f"{self.user_id}/media_publish", creation_id=cid)["id"]

    def post_reel(self, caption: str, hashtags: list[str], video_url: str, cover_url: str | None = None) -> str:
        caption = caption.strip()
        if hashtags:
            caption += "\n\n" + " ".join("#" + h for h in hashtags[:5])   # Instagram hard limit: 5
        params = dict(media_type="REELS", video_url=video_url, caption=caption, share_to_feed="true")
        if cover_url:
            params["cover_url"] = cover_url
        cid = self._call("POST", f"{self.user_id}/media", **params)["id"]
        self._wait(cid, timeout=900)  # video processing takes a few minutes
        return self._call("POST", f"{self.user_id}/media_publish", creation_id=cid)["id"]

    def refresh_token(self) -> str:
        """Long-lived tokens last 60 days; refreshing returns a new 60-day token."""
        r = requests.get(f"{GRAPH}/refresh_access_token",
                         params={"grant_type": "ig_refresh_token", "access_token": self.token}, timeout=30)
        r.raise_for_status()
        return r.json()["access_token"]