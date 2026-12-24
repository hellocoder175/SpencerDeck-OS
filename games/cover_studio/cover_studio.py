import os
import sys
import pygame
from sprite_pack import BUILTIN_ICONS, draw_builtin_icon, search_web_icons

GAMES_DIR = "/home/spencer/games"
PALETTES = [
    ("Cyber Neon", (14, 24, 48), (28, 95, 145), (0, 240, 220)),
    ("Crimson Horror", (32, 10, 24), (115, 22, 42), (255, 65, 85)),
    ("Gold Luxury", (38, 24, 14), (125, 78, 24), (255, 215, 65)),
    ("Emerald Arcane", (12, 38, 28), (28, 118, 78), (95, 255, 165)),
    ("Royal Violet", (26, 14, 48), (88, 36, 145), (225, 115, 255)),
    ("Blueprint Tech", (12, 34, 74), (26, 86, 175), (140, 220, 255)),
]

def make_cover(name, pal_idx, show_title=True, icon_surf=None):
    S = 512
    surf = pygame.Surface((S, S))
    _, c1, c2, acc = PALETTES[pal_idx % len(PALETTES)]
    for y in range(S):
        t = y / (S - 1)
        pygame.draw.line(surf, tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)), (0, y), (S, y))
    glow = pygame.Surface((S, S), pygame.SRCALPHA)
    for r in range(215, 20, -20):
        pygame.draw.circle(glow, (*acc, int(18 * (1 - r / 215))), (S // 2, 195), r)
    surf.blit(glow, (0, 0))
    cy = 195 if show_title else 256
    ic = icon_surf if icon_surf is not None else draw_builtin_icon("Handheld", 220)
    big = pygame.transform.smoothscale(ic, (225, 225))
    surf.blit(big, (S // 2 - 112, cy - 112))
    if show_title:
        pygame.draw.rect(surf, (12, 14, 22), (0, 360, S, 152))
        pygame.draw.line(surf, acc, (28, 360), (S - 28, 360), 5)
        fnt = pygame.font.SysFont("sans", 40, bold=True)
        words = name.upper().split()
        lines = [" ".join(words[:2]), " ".join(words[2:4])] if len(words) > 2 else [" ".join(words)]
        for i, ln in enumerate([x for x in lines if x]):
            tx = fnt.render(ln[:18], True, (248, 250, 255))
            surf.blit(tx, (S // 2 - tx.get_width() // 2, 384 + i * 48))
    pygame.draw.rect(surf, (255, 255, 255), (6, 6, S - 12, S - 12), 8, border_radius=28)
    return surf

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    if not os.path.exists("cover.png"):
        pygame.image.save(make_cover("Cover Studio", 0, True), "cover.png")
    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font = pygame.font.SysFont("sans", int(TS * 0.66), bold=True)
    font_sm = pygame.font.SysFont("sans", int(TS * 0.44), bold=True)

    games = []
    for folder in sorted(os.listdir(GAMES_DIR)):
        gpath = os.path.join(GAMES_DIR, folder)
        meta = os.path.join(gpath, "SpencerDeck_game.txt")
        if os.path.isfile(meta):
            name = folder
            with open(meta) as f:
                for l in f:
                    if l.startswith("name:"): name = l.split(":", 1)[1].strip()
            games.append({"folder": folder, "path": gpath, "name": name, "pal": len(games) % len(PALETTES), "title": True, "icon": None})

    builtin_cat = [{"name": n, "surf": draw_builtin_icon(n, 140)} for n in BUILTIN_ICONS]
    idx, mode, query, cat_items, cat_sel, msg, msg_t = 0, "STUDIO", "", builtin_cat, 0, "", 0.0
    prev_sz = int(min(320, H * 0.46))

    while True:
        dt = clock.tick(30) / 1000.0
        msg_t = max(0.0, msg_t - dt)
        screen.fill((16, 18, 26))

        if mode == "CATALOG":
            hdr = font.render(f"Catalog: '{query}_'  (Type & [ENTER] Web Search, Click/Pick, [B] Built-in, [ESC] Back)", True, (0, 235, 220))
            screen.blit(hdr, (W // 2 - hdr.get_width() // 2, 18))
            cols, cw, ch = 4, min(185, (W - 140) // 4), min(160, (H - 160) // 3)
            gx0, gy0, rects = W // 2 - (4 * cw + 54) // 2, 76, []
            for i, it in enumerate(cat_items[:12]):
                r, c = divmod(i, cols)
                rect = pygame.Rect(gx0 + c * (cw + 18), gy0 + r * (ch + 16), cw, ch)
                rects.append((i, rect))
                pygame.draw.rect(screen, (28, 32, 46), rect, border_radius=12)
                if i == cat_sel: pygame.draw.rect(screen, (0, 235, 220), rect.inflate(6, 6), 4, border_radius=14)
                ic = pygame.transform.smoothscale(it["surf"], (int(ch * 0.58), int(ch * 0.58)))
                screen.blit(ic, (rect.centerx - ic.get_width() // 2, rect.y + 12))
                lbl = font_sm.render(it["name"][:15], True, (220, 225, 235))
                screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.bottom - 26))
        else:
            hdr = font.render("Cover Studio Pro � Hybrid Picture Catalog", True, (0, 235, 220))
            screen.blit(hdr, (W // 2 - hdr.get_width() // 2, 16))
            if games:
                g = games[idx]
                art = make_cover(g["name"], g["pal"], g["title"], g["icon"])
                screen.blit(pygame.transform.smoothscale(art, (prev_sz, prev_sz)), (W // 2 - prev_sz // 2, int(H * 0.16)))
                sub = font_sm.render(f"{idx + 1}/{len(games)}: {g['name']}  |  Theme: {PALETTES[g['pal']][0]}", True, (230, 235, 245))
                screen.blit(sub, (W // 2 - sub.get_width() // 2, int(H * 0.16) + prev_sz + 10))
            tip = font_sm.render("[Left/Right]: Game  [G]: Picture Catalog  [C]: Color  [T]: Title  [S]: Save  [ESC]: Home", True, (165, 175, 195))
            screen.blit(tip, (W // 2 - tip.get_width() // 2, H - TS - 12))
            if msg_t > 0:
                ml = font.render(msg, True, (100, 250, 165))
                screen.blit(ml, (W // 2 - ml.get_width() // 2, H - TS * 2 - 18))

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit(0)
            elif ev.type == pygame.KEYDOWN:
                if mode == "CATALOG":
                    if ev.key == pygame.K_ESCAPE: mode = "STUDIO"
                    elif ev.key == pygame.K_b: cat_items = builtin_cat; cat_sel = 0
                    elif ev.key == pygame.K_LEFT and cat_items: cat_sel = (cat_sel - 1) % len(cat_items)
                    elif ev.key == pygame.K_RIGHT and cat_items: cat_sel = (cat_sel + 1) % len(cat_items)
                    elif ev.key == pygame.K_BACKSPACE: query = query[:-1]
                    elif ev.key == pygame.K_RETURN:
                        banner = font.render(f"Searching web for '{query}'...", True, (255, 225, 75))
                        screen.blit(banner, (W // 2 - banner.get_width() // 2, H // 2)); pygame.display.flip()
                        found = search_web_icons(query)
                        cat_items = found if found else builtin_cat; cat_sel = 0
                    elif ev.unicode.isprintable() and len(query) < 22: query += ev.unicode
                else:
                    if ev.key == pygame.K_ESCAPE: pygame.quit(); sys.exit(0)
                    elif ev.key == pygame.K_LEFT and games: idx = (idx - 1) % len(games)
                    elif ev.key == pygame.K_RIGHT and games: idx = (idx + 1) % len(games)
                    elif ev.key == pygame.K_c and games: games[idx]["pal"] = (games[idx]["pal"] + 1) % len(PALETTES)
                    elif ev.key == pygame.K_t and games: games[idx]["title"] = not games[idx]["title"]
                    elif ev.key == pygame.K_g and games:
                        query = ""; cat_items = builtin_cat; cat_sel = 0; mode = "CATALOG"
                    elif ev.key == pygame.K_s and games:
                        g = games[idx]
                        pygame.image.save(make_cover(g["name"], g["pal"], g["title"], g["icon"]), os.path.join(g["path"], "cover.png"))
                        msg, msg_t = f"Saved {g['name']}/cover.png!", 2.0
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and mode == "CATALOG":
                for i, rect in rects:
                    if rect.collidepoint(ev.pos):
                        games[idx]["icon"] = cat_items[i]["surf"]; mode = "STUDIO"
        pygame.display.flip()

if __name__ == "__main__":
    main()