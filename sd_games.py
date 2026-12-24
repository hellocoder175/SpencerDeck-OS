import os
import pygame
from sd_accounts import PARENTAL_PIN

GAMES_DIR = "/home/spencer/games"

def _find_entry(gpath, folder, explicit):
    if explicit and os.path.isfile(os.path.join(gpath, explicit)):
        return explicit
    for cand in ("main.py", f"{folder}.py"):
        if os.path.isfile(os.path.join(gpath, cand)):
            return cand
    for fn in sorted(os.listdir(gpath)):
        if fn.endswith(".py") and not fn.startswith("_"):
            return fn
    return "main.py"

def scan_games(tile_sz):
    items = []
    if not os.path.isdir(GAMES_DIR):
        return items
    for folder in sorted(os.listdir(GAMES_DIR)):
        gpath = os.path.join(GAMES_DIR, folder)
        meta = os.path.join(gpath, "SpencerDeck_game.txt")
        if not os.path.isfile(meta):
            continue
        info = {"folder": folder, "path": gpath, "name": folder, "entry": "", "age": 3, "verified": False}
        with open(meta, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if ":" in line:
                    k, v = [x.strip() for x in line.split(":", 1)]
                    if k == "name": info["name"] = v
                    elif k == "entry": info["entry"] = v
                    elif k in ("age", "age_rating"): info["age"] = int("".join(c for c in v if c.isdigit()) or 3)
                    elif k == "verified": info["verified"] = (v.lower() == "true")
        if not info["verified"]:
            continue
        info["entry"] = _find_entry(gpath, folder, info["entry"])
        cov = os.path.join(gpath, "cover.png")
        if os.path.isfile(cov):
            try:
                img = pygame.image.load(cov).convert_alpha()
                info["cover"] = pygame.transform.smoothscale(img, (tile_sz, tile_sz))
            except Exception:
                info["cover"] = None
        else:
            info["cover"] = None
        items.append(info)
    return items

def pegi_color(age):
    if age >= 16: return (220, 45, 55)
    if age >= 12: return (240, 140, 30)
    if age >= 7: return (145, 195, 45)
    return (65, 185, 85)

def ask_parental_pin(screen, clock, W, H, TS, game_name):
    font = pygame.font.SysFont("sans", int(TS * 0.78), bold=True)
    pin = ""
    while True:
        clock.tick(30)
        ov = pygame.Surface((W, H), pygame.SRCALPHA); ov.fill((0, 0, 0, 190)); screen.blit(ov, (0, 0))
        box = pygame.Rect(W // 2 - 220, H // 2 - 110, 440, 220)
        pygame.draw.rect(screen, (26, 30, 42), box, border_radius=16)
        pygame.draw.rect(screen, (255, 95, 105), box, 3, border_radius=16)
        t1 = font.render(f"Parental PIN for {game_name}", True, (255, 255, 255))
        t2 = font.render("*" * len(pin) + "_" * (4 - len(pin)), True, (255, 225, 70))
        screen.blit(t1, (box.centerx - t1.get_width() // 2, box.y + 34))
        screen.blit(t2, (box.centerx - t2.get_width() // 2, box.y + 115))
        for ev in pygame.event.get():
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE: return False
                elif ev.key == pygame.K_BACKSPACE: pin = pin[:-1]
                elif ev.unicode.isdigit() and len(pin) < 4:
                    pin += ev.unicode
                    if len(pin) == 4: return pin == PARENTAL_PIN
        pygame.display.flip()