import os
import io
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, HTTPServer
import pygame

BASE_DIR = "/home/spencer"
GAMES_DIR = "/home/spencer/games"

def get_game_folders():
    if not os.path.isdir(GAMES_DIR):
        return []
    return sorted(d for d in os.listdir(GAMES_DIR) if os.path.isdir(os.path.join(GAMES_DIR, d)))

class PhoneLinkHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        opts = "".join(f'<option value="{g}">{g}</option>' for g in get_game_folders())
        html = f"""<html><body style="font-family:sans-serif;background:#12141c;color:#fff;padding:20px;">
        <h2>SpencerDeck Phone Link (:8080)</h2>
        <form method="POST" enctype="multipart/form-data" style="background:#1c202e;padding:16px;border-radius:12px;margin-bottom:20px;">
          <h3>1. Upload Game Cover (Photo -> cover.png)</h3>
          <p>Target Game:<br><select name="game" style="padding:10px;width:100%;font-size:16px;">{opts}</select></p>
          <p>Pick Photo:<br><input type="file" name="cover" accept="image/*" style="font-size:16px;"></p>
          <button name="mode" value="img" style="padding:12px 20px;background:#00d2be;border:none;border-radius:8px;font-weight:bold;font-size:16px;">Upload as cover.png</button>
        </form>
        <form method="POST" enctype="multipart/form-data" style="background:#1c202e;padding:16px;border-radius:12px;">
          <h3>2. Paste & Save Code File</h3>
          <p>Filename (e.g. switch_menu.py):<br><input name="fname" style="padding:10px;width:100%;font-size:16px;"></p>
          <p><textarea name="code" rows="8" style="width:100%;font-family:monospace;"></textarea></p>
          <button name="mode" value="code" style="padding:12px 20px;background:#4b8bf5;color:#fff;border:none;border-radius:8px;font-weight:bold;font-size:16px;">Save Code</button>
        </form></body></html>"""
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(html.encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        ctype = self.headers.get("Content-Type", "")
        raw_req = f"Content-Type: {ctype}\r\n\r\n".encode() + self.rfile.read(length)
        parsed = BytesParser(policy=default).parsebytes(raw_req)

        fields, files = {}, {}
        for part in parsed.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if part.get_filename():
                files[name] = part.get_payload(decode=True)
            else:
                fields[name] = part.get_content().strip()

        if fields.get("mode") == "img" and files.get("cover"):
            game = os.path.basename(fields.get("game", ""))
            out_path = os.path.join(GAMES_DIR, game, "cover.png")
            pygame.init()
            surf = pygame.image.load(io.BytesIO(files["cover"]))
            w, h = surf.get_size()
            side = min(w, h)
            crop = surf.subsurface(((w - side) // 2, (h - side) // 2, side, side))
            pygame.image.save(pygame.transform.smoothscale(crop, (512, 512)), out_path)
            msg = f"<h3>Saved 512x512 cover.png to {game}! Tap Rescan on SpencerDeck.</h3>"
        else:
            fname = fields.get("fname", "").lstrip("/")
            code = fields.get("code", "")
            target = fname if fname.startswith("/home/spencer") else os.path.join(BASE_DIR, fname)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8") as f:
                f.write(code)
            msg = f"<h3>Saved {target}!</h3>"

        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(msg.encode())

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), PhoneLinkHandler).serve_forever()
