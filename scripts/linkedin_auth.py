"""One-time LinkedIn login helper (run on your own computer, every ~60 days).

1. In your LinkedIn app (developer.linkedin.com) > Auth tab, add redirect URL:
     http://localhost:8765/callback
2. Run:  LINKEDIN_CLIENT_ID=... LINKEDIN_CLIENT_SECRET=... python scripts/linkedin_auth.py
3. Approve in the browser. It prints LINKEDIN_ACCESS_TOKEN and LINKEDIN_AUTHOR_URN
   -> paste both into GitHub repo Settings > Secrets and variables > Actions.
"""
import http.server
import os
import secrets
import urllib.parse
import webbrowser

import requests

CID, SECRET = os.environ["LINKEDIN_CLIENT_ID"], os.environ["LINKEDIN_CLIENT_SECRET"]
REDIRECT = "http://localhost:8765/callback"
STATE = secrets.token_urlsafe(16)
SCOPES = "openid profile w_member_social"
result = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        ok = q.get("state") == STATE and "code" in q
        result.update(q if ok else {"error": q.get("error_description", "bad state")})
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Done - you can close this tab." if ok else b"Login failed - check the terminal.")

    def log_message(self, *a):
        pass


url = "https://www.linkedin.com/oauth/v2/authorization?" + urllib.parse.urlencode(
    {"response_type": "code", "client_id": CID, "redirect_uri": REDIRECT, "state": STATE, "scope": SCOPES})
print("Opening:", url)
webbrowser.open(url)
http.server.HTTPServer(("localhost", 8765), Handler).handle_request()
if "code" not in result:
    raise SystemExit(f"Auth failed: {result}")

tok = requests.post("https://www.linkedin.com/oauth/v2/accessToken", data={
    "grant_type": "authorization_code", "code": result["code"], "redirect_uri": REDIRECT,
    "client_id": CID, "client_secret": SECRET}, timeout=30).json()
access = tok["access_token"]
me = requests.get("https://api.linkedin.com/v2/userinfo", headers={"Authorization": f"Bearer {access}"}, timeout=30).json()
print("\nLINKEDIN_ACCESS_TOKEN =", access)
print("LINKEDIN_AUTHOR_URN   =", f"urn:li:person:{me['sub']}")
print(f"(expires in {tok.get('expires_in', 0) // 86400} days)")
