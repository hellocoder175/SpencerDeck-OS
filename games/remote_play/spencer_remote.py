import os
import io
import sys
import time
import socket
import threading
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from PIL import Image

PORT = 8095
LATEST_FRAME = b""
FRAME_LOCK = threading.Lock()

KEY_MAP = {
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "enter": "Return", "esc": "Escape", "space": "space",
    "1": "1", "2": "2", "3": "3", "4": "4",
    "q": "q", "w": "w", "e": "e", "r": "r", "t": "t", "b": "b", "u": "u"
}

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "spencer.local"

def capture_loop():
    """Streams Pi display at high speed using mss if available, or scrot fallback."""
    global LATEST_FRAME
    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0")
    tmp_path = "/tmp/spencer_stream.jpg"

    sct = None
    try:
        import mss
        sct = mss.mss()
    except Exception:
        sct = None

    while True:
        try:
            if sct:
                raw = sct.grab(sct.monitors[1])
                img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
            else:
                subprocess.run(["scrot", "-z", "-q", "55", "-o", tmp_path], env=env, check=True, timeout=2)
                img = Image.open(tmp_path).convert("RGB")

            img = img.resize((640, 360), Image.Resampling.BILINEAR)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=58)
            with FRAME_LOCK:
                LATEST_FRAME = buf.getvalue()
        except Exception:
            time.sleep(0.2)
        time.sleep(0.05)

def send_key(btn_name):
    xkey = KEY_MAP.get(btn_name.lower())
    if not xkey:
        return
    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0")
    try:
        subprocess.Popen(["xdotool", "key", "--clearmodifiers", xkey], env=env)
    except Exception:
        pass

def send_click(nx, ny):
    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0")
    try:
        out = subprocess.check_output(["xdotool", "getdisplaygeometry"], env=env, text=True).strip()
        sw, sh = [int(v) for v in out.split()]
        tx, ty = int(nx * sw), int(ny * sh)
        subprocess.Popen(["xdotool", "mousemove", str(tx), str(ty), "click", "1"], env=env)
    except Exception:
        pass
REMOTE_HTML = """<!DOCTYPE html><html><head>
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="SpencerDeck">
<title>SpencerDeck Remote</title>
<style>
*{box-sizing:border-box;-webkit-user-select:none;user-select:none;touch-action:manipulation}
body{margin:0;background:#14161c;color:#fff;font-family:-apple-system,sans-serif;display:flex;flex-direction:column;height:100vh;overflow:hidden;padding-top:env(safe-area-inset-top)}
.bar{display:flex;justify-content:space-between;align-items:center;padding:6px 10px;background:#1c1f26;gap:6px}
.pill{padding:6px 10px;font-size:12px;font-weight:bold;border-radius:8px;background:#2a2f3b;color:#00d2f0;border:1px solid #3c4252}
.pill:active{background:#00d2f0;color:#000}
#screen-wrap{width:100%;max-height:44vh;background:#000;display:flex;justify-content:center;align-items:center;border-bottom:2px solid #00d2f0}
#stream{width:100%;height:auto;max-height:44vh;object-fit:contain}
#pad{flex:1;display:flex;justify-content:space-between;align-items:center;padding:12px 18px}
.dpad{display:grid;grid-template-columns:repeat(3,56px);grid-template-rows:repeat(3,56px);gap:6px}
.act{display:grid;grid-template-columns:repeat(2,66px);grid-template-rows:repeat(2,66px);gap:10px}
.btn{background:#262a34;border:2px solid #3c4252;color:#fff;border-radius:14px;font-weight:bold;font-size:17px;display:flex;justify-content:center;align-items:center}
.btn:active{background:#00d2f0;color:#000;border-color:#00d2f0}
.red{background:#e60012;border-color:#ff4d5a}.blue{background:#0096c7;border-color:#00d2f0}
</style></head><body>
<div class="bar">
  <button class="pill" onclick="k('esc')">ESC</button>
  <button class="pill" onclick="k('b')">BOB</button>
  <button class="pill" onclick="k('r')">RESET</button>
  <button class="pill" onclick="toggleMode()" id="modeBtn">MODE: PAD</button>
</div>
<div id="screen-wrap"><img id="stream" src="/frame.jpg" onclick="tapScreen(event)"></div>
<div id="pad">
  <div class="dpad" id="leftPad">
    <div></div><div class="btn" ontouchstart="k('up')" onclick="k('up')">&#9650;</div><div></div>
    <div class="btn" ontouchstart="k('left')" onclick="k('left')">&#9664;</div><div></div><div class="btn" ontouchstart="k('right')" onclick="k('right')">&#9654;</div>
    <div></div><div class="btn" ontouchstart="k('down')" onclick="k('down')">&#9660;</div><div></div>
  </div>
  <div class="act" id="rightPad">
    <div class="btn blue" ontouchstart="k('space')" onclick="k('space')">SPACE</div>
    <div class="btn red" ontouchstart="k('enter')" onclick="k('enter')">A / OK</div>
    <div class="btn" ontouchstart="k('q')" onclick="k('q')">Q</div>
    <div class="btn" ontouchstart="k('e')" onclick="k('e')">E</div>
  </div>
</div>
<script>
const img=document.getElementById('stream');
setInterval(()=>{img.src='/frame.jpg?t='+Date.now();},85);
function k(key){fetch('/key?k='+encodeURIComponent(key));}
function tapScreen(e){
  const r=img.getBoundingClientRect();
  fetch('/click?x='+((e.clientX-r.left)/r.width).toFixed(3)+'&y='+((e.clientY-r.top)/r.height).toFixed(3));
}
let alt=false;
function toggleMode(){
  alt=!alt;
  document.getElementById('modeBtn').innerText=alt?'MODE: NUMS':'MODE: PAD';
  document.getElementById('rightPad').innerHTML=alt
    ?'<div class="btn red" ontouchstart="k(\\'1\\')">[1]</div><div class="btn blue" ontouchstart="k(\\'2\\')">[2]</div><div class="btn" ontouchstart="k(\\'w\\')">[W]</div><div class="btn" ontouchstart="k(\\'t\\')">[T]</div>'
    :'<div class="btn blue" ontouchstart="k(\\'space\\')">SPACE</div><div class="btn red" ontouchstart="k(\\'enter\\')">A / OK</div><div class="btn" ontouchstart="k(\\'q\\')">Q</div><div class="btn" ontouchstart="k(\\'e\\')">E</div>';
}
</script></body></html>"""
class RemoteHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/frame.jpg":
            with FRAME_LOCK:
                data = LATEST_FRAME
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if data:
                self.wfile.write(data)
        elif parsed.path == "/key":
            send_key(parse_qs(parsed.query).get("k", [""])[0])
            self.send_response(204)
            self.end_headers()
        elif parsed.path == "/click":
            qs = parse_qs(parsed.query)
            try:
                send_click(float(qs["x"][0]), float(qs["y"][0]))
            except Exception:
                pass
            self.send_response(204)
            self.end_headers()
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(REMOTE_HTML.encode("utf-8"))

def run_daemon():
    threading.Thread(target=capture_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), RemoteHandler)
    srv.serve_forever()

def run_launcher_ui():
    import pygame
    # Start detached background server if not already listening on PORT
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    already_running = (s.connect_ex(("127.0.0.1", PORT)) == 0)
    s.close()
    if not already_running:
        subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), "--daemon"],
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    W, H = screen.get_size()
    clock = pygame.time.Clock()
    f_big = pygame.font.SysFont("dejavusans", 26, bold=True)
    f_med = pygame.font.SysFont("dejavusans", 18, bold=True)
    f_sm = pygame.font.SysFont("dejavusans", 15)

    ip_url = f"http://{get_local_ip()}:{PORT}"
    qr_surf = None
    try:
        subprocess.run(["qrencode", "-o", "/tmp/remote_qr.png", "-s", "8", "-m", "2", ip_url], check=True, timeout=3)
        qr_surf = pygame.transform.scale(pygame.image.load("/tmp/remote_qr.png").convert(), (210, 210))
    except Exception:
        pass

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False

        screen.fill((22, 24, 30))
        t1 = f_big.render("SpencerDeck Remote Play Ready!", True, (0, 210, 240))
        screen.blit(t1, (W // 2 - t1.get_width() // 2, 42))

        if qr_surf:
            screen.blit(qr_surf, (W // 2 - 105, 95))

        t2 = f_med.render(f"1. Scan QR or open Safari:  {ip_url}", True, (255, 255, 255))
        t3 = f_sm.render("2. Tap Share -> 'Add to Home Screen' on iPhone to install as an App", True, (180, 190, 205))
        t4 = f_med.render("3. Press [ESC] now to return to SpencerDeck & play on your phone!", True, (65, 210, 120))
        screen.blit(t2, (W // 2 - t2.get_width() // 2, 322))
        screen.blit(t3, (W // 2 - t3.get_width() // 2, 355))
        screen.blit(t4, (W // 2 - t4.get_width() // 2, 392))

        pygame.display.flip()
        clock.tick(15)

    pygame.quit()

if __name__ == "__main__":
    if "--daemon" in sys.argv:
        run_daemon()
    else:
        run_launcher_ui()
