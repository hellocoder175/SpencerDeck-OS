import os, sys, time, subprocess, pygame
from sd_accounts import start_link_server
from sd_signin import run_signin_screen
from sd_games import scan_games, pegi_color, ask_parental_pin
from sd_dock import render_dock, toggle_wifi, launch_upload_server
from sd_logo import show_launch_screen
try:
    from sd_sfx import play_tick, play_select, play_back
except Exception:
    play_tick = play_select = play_back = lambda: None

OS_VERSION = "v2.1"
WALL_PATH = os.path.expanduser("~/spencer_wallpaper.png")

def launch_app(script_path, W, H, app_name=""):
    folder = os.path.dirname(script_path)
    if not os.path.isfile(script_path) and os.path.isdir(folder):
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".py") and not fn.startswith("_"):
                script_path = os.path.join(folder, fn); break
    py = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else sys.executable
    surf = pygame.display.get_surface()
    if surf: show_launch_screen(surf, W, H, app_name)
    proc = subprocess.Popen([py, script_path], cwd=folder)
    pygame.time.wait(500); pygame.event.pump()
    res_code = proc.wait()
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    if res_code == 42:
        show_launch_screen(screen, W, H, f"SpencerDeck {OS_VERSION}")
        pygame.quit(); os.execv(py, [py, os.path.abspath(__file__)])
    screen.fill((0, 0, 0)); pygame.display.flip()
    return screen

def main():
    pygame.init(); start_link_server()
    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font_lg = pygame.font.SysFont("sans", int(TS * 0.85), bold=True)
    font_sm = pygame.font.SysFont("sans", int(TS * 0.50), bold=True)

    user = run_signin_screen(screen, clock, W, H, TS)
    if not user: pygame.quit(); sys.exit(0)

    tile_sz = int(min(220, H * 0.34))
    games = scan_games(tile_sz)
    sel, dock_idx, focus_dock, dark, use_wall, toast, toast_t = 0, 0, False, True, True, "", 0.0
    wall_surf, wall_mtime = None, 0.0

    def run_dock_action(idx):
        nonlocal screen, games, dark, use_wall, user, toast, toast_t
        play_select()
        if idx == 0: screen = launch_app("/home/spencer/games/SpencerDeck_ai/spencer_ai.py", W, H, "Bob AI")
        elif idx == 1: games = scan_games(tile_sz); toast, toast_t = "Games Rescanned!", 1.8
        elif idx == 2: toast, toast_t = toggle_wifi(), 2.0
        elif idx == 3: toast, toast_t = launch_upload_server(), 2.2
        elif idx == 4:
            if use_wall and os.path.exists(WALL_PATH): use_wall = False
            else: dark = not dark; use_wall = True
        elif idx == 5:
            u2 = run_signin_screen(screen, clock, W, H, TS)
            if u2: user = u2

    while True:
        dt = clock.tick(60) / 1000.0
        toast_t = max(0.0, toast_t - dt)
        if use_wall and os.path.exists(WALL_PATH):
            mt = os.path.getmtime(WALL_PATH)
            if wall_surf is None or mt != wall_mtime:
                wall_mtime = mt; wall_surf = pygame.transform.smoothscale(pygame.image.load(WALL_PATH).convert(), (W, H))
            screen.blit(wall_surf, (0, 0))
        else: screen.fill((22, 24, 32) if dark else (238, 241, 246))

        fg = (245, 247, 252) if (dark or use_wall) else (30, 34, 44)
        u_rect = pygame.Rect(24, 18, 220, 46)
        pygame.draw.rect(screen, tuple(user.get("color", [230, 55, 70])), u_rect, border_radius=23)
        utxt = font_sm.render(f"{user['name']} ({user['age']}+) [U]", True, (255, 255, 255))
        screen.blit(utxt, (u_rect.centerx - utxt.get_width() // 2, u_rect.centery - utxt.get_height() // 2))
        clk = font_lg.render(f"{OS_VERSION}  {time.strftime('%I:%M %p')}", True, fg)
        screen.blit(clk, (W - clk.get_width() - 28, 20))

        cy, tile_rects = int(H * 0.34), []
        if games:
            sel = sel % len(games)
            if not focus_dock:
                lbl = font_lg.render(games[sel]["name"], True, (0, 230, 215))
                screen.blit(lbl, (W // 2 - lbl.get_width() // 2, cy - int(TS * 1.35)))
            start_x = W // 2 - tile_sz // 2 - sel * (tile_sz + 26)
            for i, g in enumerate(games):
                r = pygame.Rect(start_x + i * (tile_sz + 26), cy, tile_sz, tile_sz)
                tile_rects.append((i, r))
                if r.right < 0 or r.left > W: continue
                if g["cover"]: screen.blit(g["cover"], r.topleft)
                else:
                    pygame.draw.rect(screen, (52, 60, 82), r, border_radius=16)
                    nt = font_sm.render(g["name"][:14], True, (255, 255, 255))
                    screen.blit(nt, (r.centerx - nt.get_width() // 2, r.centery - nt.get_height() // 2))
                badge = pygame.Rect(r.right - 46, r.bottom - 34, 40, 28)
                pygame.draw.rect(screen, pegi_color(g["age"]), badge, border_radius=6)
                bt = font_sm.render(f"{g['age']}+", True, (255, 255, 255))
                screen.blit(bt, (badge.centerx - bt.get_width() // 2, badge.centery - bt.get_height() // 2))
                if i == sel and not focus_dock: pygame.draw.rect(screen, (0, 235, 220), r.inflate(10, 10), 5, border_radius=18)

        dock_rects, hovered = render_dock(screen, font_sm, W, H, TS, dark or use_wall, focus_dock, dock_idx, pygame.mouse.get_pos())
        if hovered is not None: dock_idx = hovered
        if toast_t > 0:
            tl = font_sm.render(toast, True, (110, 250, 175))
            screen.blit(tl, (W // 2 - tl.get_width() // 2, int(H * 0.74)))

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                play_back(); pygame.quit(); sys.exit(0)
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_DOWN: focus_dock = True; play_tick()
                elif ev.key == pygame.K_UP: focus_dock = False; play_tick()
                elif ev.key == pygame.K_LEFT:
                    play_tick()
                    if focus_dock: dock_idx = (dock_idx - 1) % 6
                    elif games: sel = (sel - 1) % len(games)
                elif ev.key == pygame.K_RIGHT:
                    play_tick()
                    if focus_dock: dock_idx = (dock_idx + 1) % 6
                    elif games: sel = (sel + 1) % len(games)
                elif ev.key == pygame.K_u:
                    play_select(); u2 = run_signin_screen(screen, clock, W, H, TS)
                    if u2: user = u2
                elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if focus_dock: run_dock_action(dock_idx)
                    elif games:
                        g = games[sel]
                        if g["age"] <= user["age"] or ask_parental_pin(screen, clock, W, H, TS, g["name"]):
                            screen = launch_app(os.path.join(g["path"], g["entry"]), W, H, g["name"])
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if u_rect.collidepoint(ev.pos):
                    play_select(); u2 = run_signin_screen(screen, clock, W, H, TS)
                    if u2: user = u2
                for i, r in tile_rects:
                    if r.collidepoint(ev.pos):
                        focus_dock = False
                        if sel == i:
                            g = games[i]
                            if g["age"] <= user["age"] or ask_parental_pin(screen, clock, W, H, TS, g["name"]):
                                screen = launch_app(os.path.join(g["path"], g["entry"]), W, H, g["name"])
                        else: sel = i; play_tick()
                for i, _, r in dock_rects:
                    if r.collidepoint(ev.pos): focus_dock = True; dock_idx = i; run_dock_action(i)
        pygame.display.flip()

if __name__ == "__main__": main()
