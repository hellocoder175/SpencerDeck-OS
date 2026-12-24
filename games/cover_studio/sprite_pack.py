import io
import ssl
import json
import math
import urllib.parse
import urllib.request
import pygame

BUILTIN_ICONS = [
    "Bear", "Samurai", "Soul Heart", "Crystal Sword",
    "Starfighter", "Ace Card", "Doom Visor", "Forge Anvil",
    "Handheld", "Gold Crown", "Robot Bot", "Arcade Star",
]

def draw_builtin_icon(name, size=220):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx, cy = size // 2, size // 2
    if name == "Bear":
        for ex in (-56, 56):
            pygame.draw.circle(s, (130, 78, 38), (cx + ex, cy - 50), 25)
            pygame.draw.circle(s, (190, 135, 85), (cx + ex, cy - 50), 13)
        pygame.draw.circle(s, (152, 94, 48), (cx, cy), 64)
        pygame.draw.ellipse(s, (215, 165, 115), (cx - 40, cy + 5, 80, 44))
        for ox in (-22, 22):
            pygame.draw.circle(s, (20, 20, 26), (cx + ox, cy - 14), 12)
            pygame.draw.circle(s, (255, 45, 65), (cx + ox, cy - 14), 6)
        pygame.draw.rect(s, (24, 26, 34), (cx - 32, cy - 92, 64, 34), border_radius=5)
    elif name == "Samurai":
        pygame.draw.polygon(s, (235, 245, 255), [(cx - 56, cy + 52), (cx + 66, cy - 66), (cx + 74, cy - 56), (cx - 44, cy + 62)])
        pygame.draw.line(s, (255, 210, 55), (cx - 64, cy + 24), (cx - 24, cy + 64), 12)
        pygame.draw.circle(s, (225, 45, 60), (cx + 28, cy + 28), 26)
    elif name == "Soul Heart":
        pts = [(cx, cy + 58), (cx - 64, cy - 6), (cx - 32, cy - 50), (cx, cy - 18), (cx + 32, cy - 50), (cx + 64, cy - 6)]
        pygame.draw.polygon(s, (245, 25, 50), pts)
    elif name == "Crystal Sword":
        pygame.draw.polygon(s, (110, 235, 255), [(cx, cy - 76), (cx + 18, cy + 24), (cx - 18, cy + 24)])
        pygame.draw.rect(s, (255, 205, 55), (cx - 38, cy + 22, 76, 13), border_radius=5)
        pygame.draw.rect(s, (135, 78, 42), (cx - 10, cy + 35, 20, 30), border_radius=4)
    elif name == "Starfighter":
        pygame.draw.polygon(s, (240, 246, 255), [(cx, cy - 68), (cx + 54, cy + 50), (cx, cy + 30), (cx - 54, cy + 50)])
        pygame.draw.circle(s, (255, 115, 45), (cx - 22, cy + 56), 11)
        pygame.draw.circle(s, (255, 115, 45), (cx + 22, cy + 56), 11)
    elif name == "Ace Card":
        pygame.draw.rect(s, (248, 250, 255), (cx - 50, cy - 68, 100, 136), border_radius=14)
        pygame.draw.polygon(s, (235, 42, 62), [(cx, cy - 30), (cx + 26, cy), (cx, cy + 30), (cx - 26, cy)])
    elif name == "Doom Visor":
        pygame.draw.rect(s, (55, 115, 65), (cx - 56, cy - 60, 112, 120), border_radius=24)
        pygame.draw.polygon(s, (255, 175, 40), [(cx - 42, cy - 18), (cx + 42, cy - 18), (cx + 32, cy + 18), (cx - 32, cy + 18)])
    elif name == "Forge Anvil":
        pygame.draw.polygon(s, (180, 195, 215), [(cx - 64, cy - 16), (cx + 64, cy - 16), (cx + 40, cy + 20), (cx - 40, cy + 20)])
        pygame.draw.rect(s, (120, 135, 155), (cx - 28, cy + 20, 56, 32))
    elif name == "Gold Crown":
        pygame.draw.polygon(s, (255, 215, 50), [(cx - 58, cy + 36), (cx - 58, cy - 28), (cx - 24, cy + 4), (cx, cy - 42), (cx + 24, cy + 4), (cx + 58, cy - 28), (cx + 58, cy + 36)])
    elif name == "Robot Bot":
        pygame.draw.rect(s, (165, 180, 200), (cx - 52, cy - 44, 104, 88), border_radius=14)
        pygame.draw.circle(s, (0, 240, 220), (cx - 22, cy - 6), 12)
        pygame.draw.circle(s, (0, 240, 220), (cx + 22, cy - 6), 12)
    elif name == "Arcade Star":
        pts = [(cx + math.cos(i * math.pi / 5 - math.pi / 2) * (66 if i % 2 == 0 else 28),
                cy + math.sin(i * math.pi / 5 - math.pi / 2) * (66 if i % 2 == 0 else 28)) for i in range(10)]
        pygame.draw.polygon(s, (255, 220, 60), pts)
    else:
        pygame.draw.rect(s, (0, 235, 220), (cx - 62, cy - 48, 124, 96), 7, border_radius=18)
        pygame.draw.circle(s, (255, 255, 255), (cx - 26, cy), 12)
        pygame.draw.circle(s, (255, 255, 255), (cx + 26, cy), 12)
    return s

def search_web_icons(query, size=140, limit=12):
    out = []
    ctx = ssl._create_unverified_context()
    try:
        q = urllib.parse.quote(query.strip() or "game", safe="")
        host = "api." + "iconify.design"
        url = f"https://{host}/search?query={q}&limit={limit}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
            icons = json.loads(r.read().decode("utf-8")).get("icons", [])
        for iid in icons[:limit]:
            pre, nm = iid.split(":", 1)
            purl = f"https://{host}/{pre}/{nm}.png?color=%23ffffff&height={size}"
            with urllib.request.urlopen(urllib.request.Request(purl, headers={"User-Agent": "Mozilla/5.0"}), timeout=6, context=ctx) as r2:
                raw = r2.read()
            if len(raw) > 100:
                surf = pygame.image.load(io.BytesIO(raw)).convert_alpha()
                out.append({"name": nm, "surf": pygame.transform.smoothscale(surf, (size, size))})
    except Exception:
        pass
    return out