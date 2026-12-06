"""Post to a LinkedIn personal profile (self-serve "Share on LinkedIn" product, w_member_social).
Company-page posting needs LinkedIn's Community Management API approval; once you have it,
set LINKEDIN_AUTHOR_URN=urn:li:organization:<id> and it works with the same code."""
from __future__ import annotations

import datetime as dt
import os
import re
import time
import urllib.parse
from pathlib import Path

import requests

API = "https://api.linkedin.com/rest"


def _escape_little_text(text: str) -> str:
    # LinkedIn "little text" format reserves these characters.
    return re.sub(r"([\\|{}@\[\]()<>#*_~])", r"\\\1", text)


def build_commentary(text: str, hashtags: list[str]) -> str:
    body = _escape_little_text(text.strip())
    if hashtags:
        body += "\n\n" + " ".join("{hashtag|\\#|%s}" % re.sub(r"\W", "", h) for h in hashtags)
    return body


class LinkedIn:
    def __init__(self) -> None:
        self.token = os.environ["LINKEDIN_ACCESS_TOKEN"]
        self.author = os.getenv("LINKEDIN_AUTHOR_URN") or self._me()
        self.version = os.getenv("LINKEDIN_VERSION") or self._find_version()

    def _h(self, version: str | None = None) -> dict:
        return {"Authorization": f"Bearer {self.token}", "LinkedIn-Version": version or self.version,
                "X-Restli-Protocol-Version": "2.0.0", "Content-Type": "application/json"}

    def _me(self) -> str:
        r = requests.get("https://api.linkedin.com/v2/userinfo", headers={"Authorization": f"Bearer {self.token}"}, timeout=30)
        r.raise_for_status()
        return f"urn:li:person:{r.json()['sub']}"

    def _find_version(self) -> str:
        """LinkedIn versions are YYYYMM and expire after ~1 year; pick the newest live one."""
        d = dt.date.today().replace(day=1)
        for _ in range(14):
            v = f"{d:%Y%m}"
            r = requests.post(f"{API}/images?action=initializeUpload", headers=self._h(v),
                              json={"initializeUploadRequest": {"owner": self.author}}, timeout=30)
            if r.status_code != 426 and "VERSION" not in r.text.upper():
                return v
            d = (d - dt.timedelta(days=1)).replace(day=1)
        raise RuntimeError("Could not find an active LinkedIn-Version; set LINKEDIN_VERSION=YYYYMM")

    def upload_image(self, path: Path) -> str:
        r = requests.post(f"{API}/images?action=initializeUpload", headers=self._h(),
                          json={"initializeUploadRequest": {"owner": self.author}}, timeout=30)
        r.raise_for_status()
        val = r.json()["value"]
        up = requests.put(val["uploadUrl"], data=path.read_bytes(),
                          headers={"Authorization": f"Bearer {self.token}"}, timeout=120)
        up.raise_for_status()
        return val["image"]

    def upload_video(self, path: Path) -> str:
        data = path.read_bytes()
        r = requests.post(f"{API}/videos?action=initializeUpload", headers=self._h(), timeout=30, json={
            "initializeUploadRequest": {"owner": self.author, "fileSizeBytes": len(data),
                                        "uploadCaptions": False, "uploadThumbnail": False}})
        r.raise_for_status()
        val = r.json()["value"]
        etags = []
        for part in val["uploadInstructions"]:
            chunk = data[part["firstByte"]:part["lastByte"] + 1]
            up = requests.put(part["uploadUrl"], data=chunk, timeout=300,
                              headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/octet-stream"})
            up.raise_for_status()
            etags.append(up.headers.get("ETag") or up.headers.get("etag"))
        fin = requests.post(f"{API}/videos?action=finalizeUpload", headers=self._h(), timeout=60, json={
            "finalizeUploadRequest": {"video": val["video"], "uploadToken": val.get("uploadToken", ""), "uploadedPartIds": etags}})
        if fin.status_code >= 300:
            raise RuntimeError(f"LinkedIn video finalize failed {fin.status_code}: {fin.text[:400]}")
        urn = val["video"]
        for _ in range(60):  # wait until LinkedIn has processed it
            st = requests.get(f"{API}/videos/{urllib.parse.quote(urn, safe='')}", headers=self._h(), timeout=30)
            status = st.json().get("status") if st.ok else None
            if status == "AVAILABLE":
                return urn
            if status == "PROCESSING_FAILED":
                raise RuntimeError("LinkedIn could not process the video")
            time.sleep(5)
        return urn  # still processing; LinkedIn will publish once ready

    def post(self, text: str, hashtags: list[str], images: list[Path], alt: str = "",
             video: Path | None = None, title: str = "") -> str:
        if video:
            content = {"media": {"id": self.upload_video(video), "title": title[:200]}}
            return self._create(text, hashtags, content)
        ids = [self.upload_image(p) for p in images]
        if len(ids) == 1:
            content = {"media": {"id": ids[0], "altText": alt[:4000]}}
        else:
            content = {"multiImage": {"images": [{"id": i, "altText": alt[:4000]} for i in ids]}}
        return self._create(text, hashtags, content)

    def _create(self, text: str, hashtags: list[str], content: dict) -> str:
        body = {
            "author": self.author,
            "commentary": build_commentary(text, hashtags),
            "visibility": "PUBLIC",
            "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []},
            "content": content,
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False,
        }
        r = requests.post(f"{API}/posts", headers=self._h(), json=body, timeout=60)
        if r.status_code >= 300:
            raise RuntimeError(f"LinkedIn post failed {r.status_code}: {r.text[:500]}")
        return r.headers.get("x-restli-id", "ok")
