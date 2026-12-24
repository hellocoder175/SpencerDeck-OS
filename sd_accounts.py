import os
import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

USERS_FILE = os.path.expanduser("~/spencer_users.json")
PARENTAL_PIN = "0000"

DEFAULT_USERS = [
    {"name": "Spencer", "age": 13, "password": "", "linked_email": "", "color": [230, 55, 70]},
    {"name": "Brother", "age": 5, "password": "", "linked_email": "", "color": [55, 165, 240]},
]

def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r") as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    return data
        except Exception:
            pass
    save_users(DEFAULT_USERS)
    return list(DEFAULT_USERS)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

class LinkHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        html = """<html><body style="font-family:sans-serif;background:#12141c;color:#fff;padding:24px;">
        <h2>SpencerDeck Account Manager</h2>
        <form method="POST">
          <p>Profile Name:<br><input name="name" value="Spencer" style="padding:8px;width:90%;"></p>
          <p>Age:<br><input name="age" type="number" value="13" style="padding:8px;width:90%;"></p>
          <p>Password (leave blank for none):<br><input name="pw" type="password" style="padding:8px;width:90%;"></p>
          <p>SpencerDeck Email / Handle:<br><input name="email" placeholder="spencer@spencerdeck.local" style="padding:8px;width:90%;"></p>
          <button name="action" value="save" style="padding:12px 20px;background:#00d2be;border:none;border-radius:8px;font-weight:bold;">Save & Link</button>
          <button name="action" value="delete" style="padding:12px 20px;background:#e63746;color:#fff;border:none;border-radius:8px;font-weight:bold;margin-left:8px;">Delete Profile</button>
        </form></body></html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = urllib.parse.parse_qs(self.rfile.read(length).decode())
        name = body.get("name", ["Spencer"])[0].strip() or "Spencer"
        action = body.get("action", ["save"])[0]
        users = load_users()

        if action == "delete":
            if len(users) <= 1:
                msg = b"<h3>Cannot delete the last remaining profile!</h3>"
            else:
                users = [u for u in users if u["name"].lower() != name.lower()]
                save_users(users)
                msg = b"<h3>Profile deleted! Look at your SpencerDeck screen.</h3>"
            self.send_response(200); self.end_headers(); self.wfile.write(msg)
            return

        age = int(body.get("age", ["13"])[0] or 13)
        pw = body.get("pw", [""])[0]
        email = body.get("email", [""])[0].strip()
        found = False
        for u in users:
            if u["name"].lower() == name.lower():
                u.update({"name": name, "age": age, "password": pw, "linked_email": email})
                found = True
        if not found:
            users.append({"name": name, "age": age, "password": pw, "linked_email": email, "color": [75, 200, 120]})
        save_users(users)
        self.send_response(200); self.end_headers()
        self.wfile.write(b"<h3>Linked! Look at your SpencerDeck screen.</h3>")

def start_link_server():
    try:
        srv = HTTPServer(("0.0.0.0", 8090), LinkHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    except Exception:
        pass
