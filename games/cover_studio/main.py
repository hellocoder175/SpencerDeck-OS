import os
import sys
import pygame
from art_layers import PALETTES, EMBLEMS, draw_backdrop, draw_emblem_art
from net_icons import guess_query
from catalog_ui import open_catalog_browser

GAMES_DIR = "/home/spencer/games"

def auto_detect(key):
    if "fnaf" in key or "five" in key: return 1, "BEAR"
    if "samurai" in key: return 2, "SAMURAI"
    if "tale" in key: return 4, "HEART"
    if "dungeon" in key or "survivor" in key: return 3, "SWORD"
    if "invader" in key: return 0, "SHIP"
    if "atro" in key or "roulette" in key: return 2, "CARD"
    if "doom" in key or "fps" in key: return 1, "VISOR"
    return 5, "CONSOLE"

def build_cover(name, folder, pal_idx, emb_name, show_title=True, web_surf=None):
    S = 512
    surf = pygame.Surface((S, S))
    _, c1, c2, acc, fx = PALETTES[pal_idx % len(PALETTES)]
    draw_backdrop(surf, S, c1, c2, acc, fx)
    cy = 195 if show_title else 256
    if web_surf is not None:
        sh = web_surf.copy()
        sh.fill((0, 0, 0, 120), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(sh, (S // 2 - sh.get_width() // 2 + 8, cy - sh.get_height() // 2 + 10))
        surf.blit(web_surf, (S // 2 - web_surf.get_width() // 2, cy - web_surf.get_height() // 2))
    else:
        draw_emblem_art(surf, emb_name, acc, S // 2, cy)

    if show_title:
        pygame.draw.rect(surf, (12, 14, 22), (0, 360, S, 152))
        pygame.draw.line(surf, acc, (28, 360), (S - 28, 360), 5)
        font = pygame.font.SysFont("sans", 40, bold=True)
        words = name.upper().split()
        lines = [" ".join(words[:2]), " ".join(words[2:4])] if len(words) > 2 else [" ".join(words)]
        for i, line in enumerate([l for l in lines if l]):
            yy = 384 + i * 48
            sh = font.render(line[:18], True, (0, 0, 0))
            tx = font.render(line[:18], True, (248, 250, 255))
            surf.blit(sh, (S // 2 - sh.get_width() // 2 + 3, yy + 3))
            surf.blit(tx, (S // 2 - tx.get_width() // 2, yy))

    pygame.draw.rect(surf, (255, 255, 255), (6, 6, S - 12, S - 12), 8, border_radius=28)
    return surf

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    if not os.path.exists("cover.png"):
        pygame.image.save(build_cover("Cover Studio", "cover_studio", 0, "CONSOLE", True), "cover.png")
    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font = pygame.font.SysFont("sans", int(TS * 0.72), bold=True)
    font_sm = pygame.font.SysFont("sans", int(TS * 0.46), bold=True)

    games = []
    for folder in sorted(os.listdir(GAMES_DIR)):
        gpath = os.path.join(GAMES_DIR, folder)
        meta = os.path.join(gpath, "SpencerDeck_game.txt")
        if os.path.isfile(meta):
            name = folder
            with open(meta) as f:
                for l in f:
                    if l.startswith("name:"): name = l.split(":", 1)[1].strip()
            p_i, emb = auto_detect((folder + " " + name).lower())
            games.append({"folder": folder, "path": gpath, "name": name, "pal": p_i, "emb": emb, "title": True, "web": None})

    idx, msg, msg_t = 0, "", 0.0
    prev_sz = int(min(330, H * 0.48))

    while True:
        dt = clock.tick(30) / 1000.0
        msg_t = max(0.0, msg_t - dt)
        screen.fill((16, 18, 26))
        hdr = font.render("SpencerDeck Cover Studio � Picture Catalog Edition", True, (0, 235, 220))
        screen.blit(hdr, (W // 2 - hdr.get_width() // 2, 16))

        cat_btn = pygame.Rect(W // 2 - 170, int(H * 0.16) + prev_sz + 44, 340, 42)
        if games:
            g = games[idx]
            art = build_cover(g["name"], g["folder"], g["pal"], g["emb"], g["title"], g["web"])
            screen.blit(pygame.transform.smoothscale(art, (prev_sz, prev_sz)), (W // 2 - prev_sz // 2, int(H * 0.16)))
            sub = font_sm.render(f"{idx + 1}/{len(games)}: {g['name']}  |  Theme: {PALETTES[g['pal']][0]}", True, (230, 235, 245))
            screen.blit(sub, (W // 2 - sub.get_width() // 2, int(H * 0.16) + prev_sz + 10))
            pygame.draw.rect(screen, (45, 130, 240), cat_btn, border_radius=10)
            bl = font_sm.render("Browse Picture Catalog [G]", True, (255, 255, 255))
            screen.blit(bl, (cat_btn.centerx - bl.get_width() // 2, cat_btn.centery - bl.get_height() // 2))

        tip = font_sm.render("[Left/Right]: Game  [G]: Picture Catalog  [C]: Color Theme  [T]: Title  [S]: Save Cover  [ESC]: Home", True, (165, 175, 195))
        screen.blit(tip, (W // 2 - tip.get_width() // 2, H - TS - 12))
        if msg_t > 0:
            ml = font.render(msg, True, (100, 250, 165))
            screen.blit(ml, (W // 2 - ml.get_width() // 2, H - TS * 2 - 18))

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                pygame.quit(); sys.exit(0)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and games and cat_btn.collidepoint(ev.pos):
                g = games[idx]
                picked = open_catalog_browser(screen, clock, W, H, TS, guess_query(g["folder"], g["name"]))
                if picked: g["web"] = picked
            elif ev.type == pygame.KEYDOWN and games:
                g = games[idx]
                if ev.key == pygame.K_LEFT: idx = (idx - 1) % len(games)
                elif ev.key == pygame.K_RIGHT: idx = (idx + 1) % len(games)
                elif ev.key == pygame.K_c: g["pal"] = (g["pal"] + 1) % len(PALETTES)
                elif ev.key == pygame.K_t: g["title"] = not g["title"]
                elif ev.key == pygame.K_g:
                    picked = open_catalog_browser(screen, clock, W, H, TS, guess_query(g["folder"], g["name"]))
                    if picked: g["web"] = picked
                elif ev.key == pygame.K_s:
                    pygame.image.save(build_cover(g["name"], g["folder"], g["pal"], g["emb"], g["title"], g["web"]), os.path.join(g["path"], "cover.png"))
                    msg, msg_t = f"Saved {g['name']}/cover.png! Tap Rescan on Home.", 2.2
        pygame.display.flip()

if __name__ == "__main__":
    main()