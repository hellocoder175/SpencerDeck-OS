import os, sys, subprocess, pygame
sys.path.insert(0, "/home/spencer")
from sd_logo import draw_spencerdeck_logo

REPO_DIR = "/home/spencer"

def git_cmd(*args):
    try:
        res = subprocess.run(["git", *args], cwd=REPO_DIR, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
        return res.returncode == 0, res.stdout.strip()
    except Exception as e:
        return False, str(e)

def check_updates():
    if not os.path.isdir(os.path.join(REPO_DIR, ".git")):
        return "NO_REPO", "Git repo not set up yet! Run ~/github_setup.py first."
    ok, out = git_cmd("fetch", "origin", "main")
    if not ok:
        return "OFFLINE", f"Git error: {out[:50]}"
    _, behind = git_cmd("rev-list", "--count", "HEAD..origin/main")
    _, latest = git_cmd("log", "-1", "--pretty=%s", "origin/main")
    if behind.isdigit() and int(behind) > 0:
        return "READY", f"{behind} update(s) ready! {latest[:44]}"
    return "UP_TO_DATE", f"Up to date! ({latest[:44]})"

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font_lg = pygame.font.SysFont("sans", int(TS * 0.78), bold=True)
    font_sm = pygame.font.SysFont("sans", int(TS * 0.48), bold=True)
    state, msg = "IDLE", "Press [ENTER] to check GitHub for updates"

    def do_action():
        nonlocal state, msg
        b = font_sm.render("Contacting GitHub...", True, (255, 225, 75))
        screen.blit(b, (W // 2 - b.get_width() // 2, int(H * 0.68))); pygame.display.flip()
        if state == "READY":
            ok, out = git_cmd("pull", "origin", "main")
            if ok: pygame.quit(); sys.exit(42)
            state, msg = "ERROR", out[:55]
        else:
            state, msg = check_updates()

    while True:
        clock.tick(30)
        screen.fill((14, 16, 24))
        draw_spencerdeck_logo(screen, W // 2, int(H * 0.22), int(min(110, H * 0.18)))
        hdr = font_lg.render("SpencerDeck Over-the-Air System Update", True, (0, 235, 220))
        screen.blit(hdr, (W // 2 - hdr.get_width() // 2, int(H * 0.36)))
        col = (110, 250, 175) if state == "UP_TO_DATE" else ((255, 220, 70) if state == "READY" else (200, 210, 230))
        sub = font_sm.render(msg, True, col)
        screen.blit(sub, (W // 2 - sub.get_width() // 2, int(H * 0.47)))
        btn = pygame.Rect(W // 2 - 210, int(H * 0.58), 420, 50)
        pygame.draw.rect(screen, (0, 200, 185) if state == "READY" else (42, 48, 68), btn, border_radius=12)
        bt = font_sm.render("Install Update Now [ENTER]" if state == "READY" else "Check for Updates [ENTER]", True, (245, 248, 255))
        screen.blit(bt, (btn.centerx - bt.get_width() // 2, btn.centery - bt.get_height() // 2))
        tip = font_sm.render("[ENTER]: Check / Install   [P]: Push to GitHub   [ESC]: Home", True, (160, 170, 190))
        screen.blit(tip, (W // 2 - tip.get_width() // 2, H - TS - 16))
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE): pygame.quit(); sys.exit(0)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and btn.collidepoint(ev.pos): do_action()
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_RETURN, pygame.K_SPACE): do_action()
                elif ev.key == pygame.K_p:
                    git_cmd("add", "switch_menu.py", "sd_*.py", "games/")
                    git_cmd("commit", "-m", "Update from SpencerDeck console")
                    ok, out = git_cmd("push", "origin", "main")
                    msg = "Pushed local files to GitHub!" if ok else out[:55]
        pygame.display.flip()

if __name__ == "__main__": main()