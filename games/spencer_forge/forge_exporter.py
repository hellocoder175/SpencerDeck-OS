import os
import re
import json
import pygame
from forge_assets import PALETTE

GAMES_DIR = "/home/spencer/games"

def slugify(title):
    clean = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    return f"forge_{clean or 'custom_game'}"

def export_to_spencerdeck(grid, entities, cfg):
    folder_name = slugify(cfg.get("title", "My Forge Game"))
    out_dir = os.path.join(GAMES_DIR, folder_name)
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "game_data.json"), "w", encoding="utf-8") as f:
        json.dump({"grid": grid, "entities": entities, "cfg": cfg}, f)

    with open(os.path.join(out_dir, "SpencerDeck_game.txt"), "w", encoding="utf-8") as f:
        f.write(f"name: {cfg.get('title', 'My Forge Game')}\nverified: True\nentry: main.py\nage_rating: {cfg.get('age_rating', 3)}\n")

    cover = pygame.Surface((236, 236))
    cover.fill((20, 32, 54))
    pygame.draw.rect(cover, (0, 210, 240), (8, 8, 220, 220), width=4, border_radius=14)
    cell = 9
    for r, row in enumerate(grid[:14]):
        for c, eid in enumerate(row[:24]):
            if eid != "empty" and eid in entities:
                beh = entities[eid]["behavior"]
                col = {"solid": (120, 140, 175), "enemy": (235, 55, 75), "weapon": (0, 210, 240),
                       "sword": (255, 145, 40), "bounce": (250, 210, 55), "player": (65, 215, 115)}.get(beh, (200, 200, 220))
                pygame.draw.rect(cover, col, (10 + c * cell, 54 + r * cell, cell - 1, cell - 1))
    pygame.image.save(cover, os.path.join(out_dir, "cover.png"))

    launcher = (
        "import os, sys, json\n"
        "sys.path.insert(0, '/home/spencer/games/spencer_forge')\n"
        "from forge_exporter import run_playable_game\n"
        "with open(os.path.join(os.path.dirname(__file__), 'game_data.json'), 'r') as f:\n"
        "    d = json.load(f)\n"
        "run_playable_game(d['grid'], d['entities'], d['cfg'], standalone=True)\n"
    )
    with open(os.path.join(out_dir, "main.py"), "w", encoding="utf-8") as f:
        f.write(launcher)
    return f"Exported '{cfg['title']}' to /home/spencer/games/{folder_name}/!"

THEME_STYLES = {
    "cyber_city": {"sky": (16, 20, 34), "far": (28, 38, 64), "near": (42, 56, 92)},
    "dungeon_torch": {"sky": (18, 14, 22), "far": (34, 24, 42), "near": (52, 36, 62)},
    "sunset_hills": {"sky": (48, 28, 56), "far": (125, 55, 78), "near": (42, 115, 72)},
    "deep_space": {"sky": (8, 10, 18), "far": (20, 24, 44), "near": (32, 38, 68)},
}

def draw_parallax_bg(surf, W, H, cam_x, theme_name):
    st = THEME_STYLES.get(theme_name, THEME_STYLES["cyber_city"])
    surf.fill(st["sky"])
    for i in range(-1, W // 120 + 3):
        bx = int(i * 120 - (cam_x * 0.2) % 120)
        bh = 90 + ((i * 37) % 80)
        pygame.draw.rect(surf, st["far"], (bx, H - bh - 40, 100, bh + 40), border_radius=6)
    for i in range(-1, W // 90 + 3):
        bx = int(i * 90 - (cam_x * 0.45) % 90)
        bh = 50 + ((i * 53) % 60)
        pygame.draw.rect(surf, st["near"], (bx, H - bh, 78, bh), border_radius=4)
def run_playable_game(grid, entities, cfg, standalone=False):
    if standalone:
        pygame.init()
        info = pygame.display.Info()
        screen = pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN)
    else:
        screen = pygame.display.get_surface()
    W, H = screen.get_size()
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("dejavusans", 17, bold=True)

    TS = min(44, H // 15)
    tex = {}
    for eid, edata in entities.items():
        raw = pygame.Surface((16, 16), pygame.SRCALPHA)
        for y in range(16):
            for x in range(16):
                col = PALETTE[edata["sprite"][y][x] % len(PALETTE)]
                if col[3] > 0: raw.set_at((x, y), col)
        tex[eid] = pygame.transform.scale(raw, (TS, TS))

    walls, doors, enemies, items, goal_rect = [], [], [], [], None
    spawn = [2 * TS, 8 * TS]
    player_eid = next((eid for eid, e in entities.items() if e["behavior"] == "player"), "player")

    for r, row in enumerate(grid):
        for c, eid in enumerate(row):
            if eid == "empty" or eid not in entities: continue
            beh = entities[eid]["behavior"]
            rect = pygame.Rect(c * TS, r * TS, TS, TS)
            if beh == "solid": walls.append((rect, eid))
            elif beh == "door": doors.append((rect, eid))
            elif beh == "enemy": enemies.append({"rect": rect.inflate(-6, -6), "dir": 1, "eid": eid})
            elif beh == "player": spawn = [rect.x, rect.y]; player_eid = eid
            elif beh == "goal": goal_rect = (rect, eid)
            else: items.append({"rect": rect.inflate(-6, -6), "eid": eid, "beh": beh})

    player = {"x": float(spawn[0]), "y": float(spawn[1]), "vx": 0.0, "vy": 0.0, "w": TS - 8, "h": TS - 4,
              "on_ground": False, "jumps": 0, "max_jumps": 2 if cfg.get("double_jump") else 1, "facing": 1}
    state = {"coins": 0, "keys": 0, "score": 0, "frame": 0, "weapon": "gun" if cfg.get("laser_blaster") else None,
             "slash_timer": 0.0, "won": False, "dead": False}
    lasers = []
    shoot_cd = 0.0

    hook_ns = {}
    try: exec(cfg.get("custom_code", ""), {}, hook_ns)
    except Exception: pass
    on_frame_fn = hook_ns.get("on_frame")

    genre = cfg.get("genre", "platformer")
    running = True
    while running:
        dt = min(0.05, clock.tick(60) / 1000.0)
        state["frame"] += 1
        shoot_cd = max(0.0, shoot_cd - dt)
        state["slash_timer"] = max(0.0, state["slash_timer"] - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: running = False
                elif event.key == pygame.K_r and (state["won"] or state["dead"]):
                    return run_playable_game(grid, entities, cfg, standalone)
                elif event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP) and genre in ("platformer", "runner"):
                    if player["jumps"] < player["max_jumps"]:
                        player["vy"] = -cfg.get("jump_power", 520); player["jumps"] += 1
                elif event.key == pygame.K_f and state["weapon"] and shoot_cd <= 0:
                    if state["weapon"] == "gun":
                        lasers.append({"rect": pygame.Rect(int(player["x"] + TS // 2), int(player["y"] + TS // 2 - 3), 16, 6), "dir": player["facing"]})
                    else:
                        state["slash_timer"] = 0.18
                    shoot_cd = 0.22

        kp = pygame.key.get_pressed()
        kdict = {"left": kp[pygame.K_a] or kp[pygame.K_LEFT], "right": kp[pygame.K_d] or kp[pygame.K_RIGHT],
                 "up": kp[pygame.K_w] or kp[pygame.K_UP], "down": kp[pygame.K_s] or kp[pygame.K_DOWN],
                 "dash": kp[pygame.K_LSHIFT] or kp[pygame.K_RSHIFT]}

        if not state["won"] and not state["dead"]:
            spd = cfg.get("speed", 260)
            player["vx"] = spd if genre == "runner" else ((1 if kdict["right"] else 0) - (1 if kdict["left"] else 0)) * spd
            if player["vx"] != 0: player["facing"] = 1 if player["vx"] > 0 else -1
            if genre in ("topdown", "shooter"): player["vy"] = ((1 if kdict["down"] else 0) - (1 if kdict["up"] else 0)) * spd
            else: player["vy"] += cfg.get("gravity", 1350) * dt

            if on_frame_fn:
                try: on_frame_fn(player, state, kdict)
                except Exception: pass

            solid_rects = [w[0] for w in walls] + [d[0] for d in doors]
            player["x"] += player["vx"] * dt
            pr = pygame.Rect(int(player["x"]), int(player["y"]), player["w"], player["h"])
            for w in solid_rects:
                if pr.colliderect(w):
                    if player["vx"] > 0: pr.right = w.left
                    elif player["vx"] < 0: pr.left = w.right
                    player["x"] = float(pr.x)

            player["y"] += player["vy"] * dt
            pr.y = int(player["y"])
            player["on_ground"] = False
            for w in solid_rects:
                if pr.colliderect(w):
                    if player["vy"] > 0: pr.bottom = w.top; player["vy"] = 0; player["on_ground"] = True; player["jumps"] = 0
                    elif player["vy"] < 0: pr.top = w.bottom; player["vy"] = 0
                    player["y"] = float(pr.y)

            if player["y"] > 16 * TS: state["dead"] = True
            if state["keys"] > 0:
                for d in doors[:]:
                    if pr.inflate(14, 14).colliderect(d[0]):
                        doors.remove(d); state["keys"] -= 1; state["score"] += 150

            for it in items[:]:
                if pr.colliderect(it["rect"]):
                    b = it["beh"]
                    if b == "weapon": state["weapon"] = "gun"; items.remove(it); state["score"] += 200
                    elif b == "sword": state["weapon"] = "sword"; items.remove(it); state["score"] += 200
                    elif b == "key": state["keys"] += 1; items.remove(it); state["score"] += 100
                    elif b == "coin": state["coins"] += 1; items.remove(it); state["score"] += 100
                    elif b == "bounce": player["vy"] = -740; player["jumps"] = 1
                    elif b == "hazard": state["dead"] = True

            sword_box = pygame.Rect(pr.right if player["facing"] == 1 else pr.left - 34, pr.y - 4, 34, pr.h + 8) if state["slash_timer"] > 0 else None
            for l in lasers[:]:
                l["rect"].x += int(580 * l["dir"] * dt)
                if any(l["rect"].colliderect(w) for w in solid_rects) or not (0 <= l["rect"].x <= 26 * TS):
                    lasers.remove(l); continue
                for e in enemies[:]:
                    if l["rect"].colliderect(e["rect"]):
                        enemies.remove(e); state["score"] += 250
                        if l in lasers: lasers.remove(l)
                        break

            for e in enemies[:]:
                if sword_box and sword_box.colliderect(e["rect"]):
                    enemies.remove(e); state["score"] += 250; continue
                e["rect"].x += int(cfg.get("enemy_speed", 110) * e["dir"] * dt)
                if any(e["rect"].colliderect(w) for w in solid_rects): e["dir"] *= -1
                if pr.colliderect(e["rect"]): state["dead"] = True

            if goal_rect and pr.colliderect(goal_rect[0]) and state["coins"] >= cfg.get("win_coins", 0):
                state["won"] = True

        level_w = 24 * TS
        cam_x = 0 if level_w <= W else max(0, min(level_w - W, int(player["x"] - W // 2)))
        draw_parallax_bg(screen, W, H, cam_x, cfg.get("theme", "cyber_city"))

        for w, eid in walls: screen.blit(tex[eid], (w.x - cam_x, w.y))
        for d, eid in doors: screen.blit(tex[eid], (d.x - cam_x, d.y))
        for it in items: screen.blit(tex[it["eid"]], (it["rect"].x - 3 - cam_x, it["rect"].y - 3))
        for e in enemies: screen.blit(tex[e["eid"]], (e["rect"].x - 3 - cam_x, e["rect"].y - 3))
        if goal_rect: screen.blit(tex[goal_rect[1]], (goal_rect[0].x - cam_x, goal_rect[0].y))
        for l in lasers: pygame.draw.rect(screen, (0, 240, 255), (l["rect"].x - cam_x, l["rect"].y, l["rect"].w, l["rect"].h), border_radius=3)
        if state["slash_timer"] > 0:
            sb = pygame.Rect(int(player["x"] + player["w"] - cam_x) if player["facing"] == 1 else int(player["x"] - 34 - cam_x), int(player["y"] - 4), 34, player["h"] + 8)
            pygame.draw.rect(screen, (255, 165, 45), sb, border_radius=8)
        if player_eid in tex: screen.blit(tex[player_eid], (int(player["x"] - 4 - cam_x), int(player["y"] - 2)))

        w_txt = f"  |  {state['weapon'].upper()}: [F]" if state["weapon"] else ""
        hud = font.render(f"{cfg['title']}  |  SCORE:{state['score']}  COINS:{state['coins']}  KEYS:{state['keys']}{w_txt}  |  [ESC] BACK", True, (245, 248, 255))
        screen.blit(hud, (16, 12))
        if state["won"] or state["dead"]:
            msg = "STAGE CLEARED! [R] Replay  [ESC] Exit" if state["won"] else "GAME OVER! [R] Restart  [ESC] Exit"
            b = font.render(msg, True, (65, 225, 130) if state["won"] else (255, 80, 95))
            screen.blit(b, (W // 2 - b.get_width() // 2, H // 2 - 20))

        pygame.display.flip()
    if standalone: pygame.quit()

