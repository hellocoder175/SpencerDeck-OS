import os
import io
import time
import urllib.parse
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pygame

TMP_FRAME = "/tmp/sd_remote_frame.png"

def grab_jpeg():
    for cmd in (["grim", TMP_FRAME], ["scrot", TMP_FRAME], ["import", "-window", "root", TMP_FRAME]):
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1.5)
            if os.path.exists(TMP_FRAME):
                break
        except Exception:
            pass
    if not os.path.exists(TMP_FRAME):
        return None
    try:
        surf = pygame.image.load(TMP_FRAME)
        small = pygame.transform.smoothscale(surf, (640, 360))
        buf = io.BytesIO()
        pygame.image.save(small, buf, "JPEG")
        return buf.getvalue()
    except Exception:
        return None

def send_input(key=None, mx=None, my=None):
    if mx is not None and my is not None:
        info = pygame.display.Info()
        rx, ry = int(float(mx) * info.current_w), int(float(my) * info.current_h)
        subprocess.Popen(["xdotool", "mousemove", str(rx), str(ry), "click", "1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif key:
        kmap = {"up": "Up", "down": "Down", "left": "Left", "right": "Right", "a": "space", "b": "Escape", "enter": "Return"}
        xk = kmap.get(key, key)
        subprocess.Popen(["xdotool", "key", xk], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

HTML_PAGE = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<style>body{margin:0;background:#0f1118;color:#fff;font-family:sans-serif;text-align:center;user-select:none;}
img{width:100%;max-width:720px;border-bottom:2px solid #00e5d4;display:block;margin:0 auto;}
.pad{display:flex;justify-content:space-between;padding:14px 22px;max-width:720px;margin:auto;}
button{background:#232838;color:#fff;border:2px solid #00e5d4;border-radius:14px;font-size:20px;font-weight:bold;padding:16px 22px;touch-action:manipulation;}
button:active{background:#00e5d4;color:#000;}</style></head><body>
<img id="scr" src="/stream.mjpg" onclick="tap(event)">
<div class="pad">
  <div><button onclick="k('up')">&#8593;</button><br><button onclick="k('left')">&#8592;</button> <button onclick="k('down')">&#8595;</button> <button onclick="k('right')">&#8594;</button></div>
  <div><button onclick="k('a')">A / Space</button><br><br><button onclick="k('enter')">Start</button> <button onclick="k('b')">ESC</button></div>
</div>
<script>
function k(v){fetch('/input?k='+v);}
function tap(e){let r=e.target.getBoundingClientRect();fetch('/input?mx='+((e.clientX-r.left)/r.width)+'&my='+((e.clientY-r.top)/r.height));}
</script></body></html>"""

class RemoteHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
            self.wfile.write(HTML_PAGE.encode())
        elif parsed.path == "/input":
            qs = urllib.parse.parse_qs(parsed.query)
            send_input(qs.get("k", [None])[0], qs.get("mx", [None])[0], qs.get("my", [None])[0])
            self.send_response(204); self.end_headers()
        elif parsed.path == "/stream.mjpg":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            try:
                while True:
                    jpg = grab_jpeg()
                    if jpg:
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n")
                    time.sleep(0.08)
            except Exception:
                pass

if __name__ == "__main__":
    pygame.init()
    ThreadingHTTPServer(("0.0.0.0", 8095), RemoteHandler).serve_forever()