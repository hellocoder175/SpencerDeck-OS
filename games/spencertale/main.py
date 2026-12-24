import os
import sys
import pygame
from sound_fx import RetroAudio
from art_ui import draw_heart, draw_monster, draw_buttons, ensure_cover
from bullets import BulletBox

ENEMIES = [
    {"name": "SANS-BOT JR", "hp": 60, "max": 60, "acts": ["* You tell a skeleton pun. He grins!", "* You compliment his hoodie. Mercy +50%!"]},
    {"name": "GUARD-BOT 05", "hp": 80, "max": 80, "acts": ["* You polish his screen. Beep boop!", "* You offer a battery snack. Mercy +50%!"]},
]

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    ensure_cover(".")
    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font = pygame.font.SysFont("monospace", int(TS * 0.78), bold=True)
    font_sm = pygame.font.SysFont("monospace", int(TS * 0.58), bold=True)

    audio = RetroAudio()
    arena = BulletBox(W, H)
    stage, btn_idx, state = 0, 0, "MENU"
    hp, max_hp, mercy, items = 20, 20, 0, 2
    ehp = ENEMIES[0]["hp"]
    msg = "* SANS-BOT JR blocks the way!"
    bar_x, bar_dir, invuln, bob = 0.0, 1, 0.0, 0.0

    def trigger_btn(idx):
        nonlocal state, msg, bar_x, mercy, hp, items, ehp, stage
        audio.play("select")
        if idx == 0:
            state, bar_x = "FIGHT", 0.0
        elif idx == 1:
            mercy = min(100, mercy + 50)
            msg = ENEMIES[stage]["acts"][0 if mercy < 100 else 1]
            state = "MSG"
        elif idx == 2:
            if items > 0:
                items -= 1
                hp = min(max_hp, hp + 10)
                audio.play("heal")
                msg = f"* Ate Star Candy! Restored 10 HP! ({items} left)"
            else:
                msg = "* Your bag is empty!"
            state = "MSG"
        elif idx == 3:
            if mercy >= 100 or ehp <= 15:
                audio.play("spare")
                stage = (stage + 1) % len(ENEMIES)
                ehp, mercy = ENEMIES[stage]["hp"], 0
                msg = f"* YOU WON! Next challenger: {ENEMIES[stage]['name']}!"
                state = "WIN_MSG"
            else:
                msg = "* Name isn't YELLOW yet! Try ACTing first!"
                state = "MSG"

    running = True
    while running:
        dt = min(0.05, clock.tick(60) / 1000.0)
        bob += dt
        invuln = max(0.0, invuln - dt)
        btn_rects = draw_buttons(screen, font, W, H, TS, btn_idx, state == "MENU")

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                running = False
            elif ev.type == pygame.KEYDOWN:
                if state == "MENU":
                    if ev.key in (pygame.K_LEFT, pygame.K_a):
                        btn_idx = (btn_idx - 1) % 4; audio.play("move")
                    elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                        btn_idx = (btn_idx + 1) % 4; audio.play("move")
                    elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                        trigger_btn(btn_idx)
                elif state == "FIGHT" and ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                    dmg = max(8, int(32 * (1.0 - abs(bar_x - 0.5) * 1.8)))
                    ehp = max(0, ehp - dmg); audio.play("slash")
                    msg = f"* Direct hit for {dmg} DMG!"
                    state = "MSG"
                elif state in ("MSG", "WIN_MSG") and ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                    if state == "WIN_MSG": state = "MENU"
                    else: state = "DODGE"; arena.start_wave(stage)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if state == "MENU":
                    for i, r in enumerate(btn_rects):
                        if r.collidepoint(ev.pos): btn_idx = i; trigger_btn(i)
                elif state == "FIGHT":
                    dmg = max(8, int(32 * (1.0 - abs(bar_x - 0.5) * 1.8)))
                    ehp = max(0, ehp - dmg); audio.play("slash"); msg = f"* Hit for {dmg} DMG!"; state = "MSG"
                elif state in ("MSG", "WIN_MSG"):
                    if state == "WIN_MSG": state = "MENU"
                    else: state = "DODGE"; arena.start_wave(stage)

        screen.fill((10, 10, 14))
        draw_monster(screen, W // 2, int(H * 0.24), max(1.0, H / 620.0), stage, bob)
        name_col = (255, 235, 50) if mercy >= 100 else (255, 255, 255)
        hdr = font.render(f"{ENEMIES[stage]['name']}  HP:{ehp}  MERCY:{mercy}%", True, name_col)
        screen.blit(hdr, (W // 2 - hdr.get_width() // 2, 16))

        if state == "DODGE":
            mpos = pygame.mouse.get_pos() if pygame.mouse.get_pressed()[0] else None
            hit, done = arena.update(dt, pygame.key.get_pressed(), mpos)
            arena.draw(screen)
            if invuln <= 0 or int(invuln * 18) % 2 == 0:
                draw_heart(screen, arena.hx, arena.hy, 10)
            if hit and invuln <= 0:
                hp = max(1, hp - 3); invuln = 0.8; audio.play("hit")
            if done:
                state = "MENU"; msg = "* Blue attacks won't hurt if you stay still!"
        else:
            box = pygame.Rect(60, int(H * 0.44), W - 120, int(H * 0.30))
            pygame.draw.rect(screen, (255, 255, 255), box, 4)
            screen.blit(font.render(msg, True, (255, 255, 255)), (box.x + 24, box.y + 24))
            if state == "FIGHT":
                bar_x += bar_dir * dt * 1.15
                if bar_x >= 1.0 or bar_x <= 0.0: bar_dir *= -1; bar_x = max(0.0, min(1.0, bar_x))
                pygame.draw.rect(screen, (255, 235, 50), (box.centerx - 8, box.y + 85, 16, 70))
                cx = box.x + 30 + int(bar_x * (box.width - 60))
                pygame.draw.rect(screen, (255, 255, 255), (cx - 5, box.y + 80, 10, 80))

        hp_txt = font_sm.render(f"SPENCER  LV 1   HP {hp}/{max_hp}   [ESC]: Home", True, (255, 255, 255))
        screen.blit(hp_txt, (60, int(H * 0.76)))
        pygame.display.flip()

    pygame.quit(); sys.exit(0)

if __name__ == "__main__":
    main()
