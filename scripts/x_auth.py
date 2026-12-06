"""One-time X (Twitter) login helper. Run on your own computer.

1. developer.x.com -> your app -> User authentication settings:
     App permissions: Read and write · Type: Web App (confidential) · Callback: http://localhost:8766/callback
2. Run:  X_CLIENT_ID=... X_CLIENT_SECRET=... python scripts/x_auth.py
3. Approve in the browser. Paste the printed X_REFRESH_TOKEN (plus X_CLIENT_ID / X_CLIENT_SECRET)
   into GitHub repo secrets. The agent refreshes and rotates it automatically after that (needs GH_PAT).
"""
import base64
import hashlib
import http.server
import os
import secrets
import urllib.parse
import webbrowser

import requests

CID, SECRET = os.environ["X_CLIENT_ID"], os.getenv("X_CLIENT_SECRET", "")
REDIRECT = "http://localhost:8766/callback"
STATE = secrets.token_urlsafe(16)
VERIFIER = secrets.token_urlsafe(64)
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).rstrip(b"=").decode()
SCOPES = "tweet.read tweet.write users.read media.write offline.access"
result = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        ok = q.get("state") == STATE and "code" in q
        result.update(q if ok else {"error": q.get("error", "bad state")})
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Done - you can close this tab." if ok else b"Login failed - check the terminal.")

    def log_message(self, *a):
        pass


url = "https://x.com/i/oauth2/authorize?" + urllib.parse.urlencode({
    "response_type": "code", "client_id": CID, "redirect_uri": REDIRECT, "scope": SCOPES, "state": STATE,
    "code_challenge": CHALLENGE, "code_challenge_method": "S256"})
print("Opening:", url)
webbrowser.open(url)
http.server.HTTPServer(("localhost", 8766), Handler).handle_request()
if "code" not in result:
    raise SystemExit(f"Auth failed: {result}")
headers = {"Content-Type": "application/x-www-form-urlencoded"}
if SECRET:
    headers["Authorization"] = "Basic " + base64.b64encode(f"{CID}:{SECRET}".encode()).decode()
tok = requests.post("https://api.x.com/2/oauth2/token", headers=headers, timeout=30, data={
    "grant_type": "authorization_code", "code": result["code"], "redirect_uri": REDIRECT,
    "code_verifier": VERIFIER, "client_id": CID}).json()
if "refresh_token" not in tok:
    raise SystemExit(f"No refresh token returned: {tok}")
print("\nX_REFRESH_TOKEN =", tok["refresh_token"])
print("(also save X_CLIENT_ID and X_CLIENT_SECRET as secrets)")
