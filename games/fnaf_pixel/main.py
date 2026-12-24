import random, pygame
from audio_art import init_audio, build_assets
from game_ai import CAM_NAMES, create_animatronics, update_animatronics, use_audio_lure

init_audio()
SFX, HUM, SP = build_assets()
HUM.play(-1)

scr = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
SW, SH = scr.get_size()
clk = pygame.time.Clock()
f_big = pygame.font.SysFont(None, 54)
f_med = pygame.font.SysFont(None, 32)
f_sm  = pygame.font.SysFont(None, 24)

def reset_night(night_num=1):
    return {
        "night": night_num,
        "time_ms": 0,           # 60,000 ms per in-game hour -> 360,000 ms (6 mins) = 6 AM
        "power": 100.0,
        "doors": {"left": False, "right": False},
        "lights": {"left": False, "right": False},
        "cam_open": False,
        "cur_cam": 0,
        "lure_cd": 0,
        "bots": create_animatronics(night_num),
        "state": "PLAY",        # PLAY, SCARE, WIN, OUTAGE
        "scare_bot": "bear",
        "scare_tmr": 0,
    }

G = reset_night(1)

while True:
    dt = clk.tick(60)
    SW, SH = scr.get_size()

    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_q)):
            pygame.quit(); raise SystemExit

        if e.type == pygame.KEYDOWN:
            if G["state"] in ("SCARE", "WIN"):
                if e.key == pygame.K_r:
                    nxt = G["night"] + 1 if G["state"] == "WIN" else G["night"]
                    G = reset_night(nxt)
                continue

            if G["state"] == "PLAY":
                if e.key == pygame.K_SPACE:
                    G["cam_open"] = not G["cam_open"]
                    G["lights"] = {"left": False, "right": False}
                    SFX["cam"].play()
                elif not G["cam_open"]:
                    if e.key == pygame.K_a:
                        G["doors"]["left"] = not G["doors"]["left"]; SFX["door"].play()
                    elif e.key == pygame.K_d:
                        G["doors"]["right"] = not G["doors"]["right"]; SFX["door"].play()
                    elif e.key == pygame.K_q:
                        G["lights"]["left"] = not G["lights"]["left"]
                        G["lights"]["right"] = False; SFX["light"].play()
                    elif e.key == pygame.K_e:
                        G["lights"]["right"] = not G["lights"]["right"]
                        G["lights"]["left"] = False; SFX["light"].play()
                else:
                    if e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        G["cur_cam"] = e.key - pygame.K_1; SFX["cam"].play()
                    elif e.key == pygame.K_f and G["lure_cd"] <= 0:
                        use_audio_lure(G["bots"], G["cur_cam"], SFX)
                        G["lure_cd"] = 6000

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            mx, my = e.pos
            if G["state"] in ("SCARE", "WIN"):
                nxt = G["night"] + 1 if G["state"] == "WIN" else G["night"]
                G = reset_night(nxt); continue

            if G["state"] == "PLAY":
                # Bottom Camera Tablet Toggle Bar
                if SH - 65 <= my <= SH - 15 and SW//2 - 180 <= mx <= SW//2 + 180:
                    G["cam_open"] = not G["cam_open"]
                    G["lights"] = {"left": False, "right": False}
                    SFX["cam"].play()
                elif not G["cam_open"]:
                    # Left / Right Office Door & Light Buttons
                    if 35 <= mx <= 135 and SH//2 - 60 <= my <= SH//2 - 5:
                        G["doors"]["left"] = not G["doors"]["left"]; SFX["door"].play()
                    elif 35 <= mx <= 135 and SH//2 + 10 <= my <= SH//2 + 65:
                        G["lights"]["left"] = not G["lights"]["left"]; G["lights"]["right"] = False; SFX["light"].play()
                    elif SW - 135 <= mx <= SW - 35 and SH//2 - 60 <= my <= SH//2 - 5:
                        G["doors"]["right"] = not G["doors"]["right"]; SFX["door"].play()
                    elif SW - 135 <= mx <= SW - 35 and SH//2 + 10 <= my <= SH//2 + 65:
                        G["lights"]["right"] = not G["lights"]["right"]; G["lights"]["left"] = False; SFX["light"].play()
                else:
                    # Camera Selector Buttons & Audio Lure
                    for i in range(4):
                        bx = SW - 280
                        by = 140 + i * 58
                        if bx <= mx <= bx + 230 and by <= my <= by + 46:
                            G["cur_cam"] = i; SFX["cam"].play()
                    if SW - 280 <= mx <= SW - 50 and 400 <= my <= 450 and G["lure_cd"] <= 0:
                        use_audio_lure(G["bots"], G["cur_cam"], SFX)
                        G["lure_cd"] = 6000
    # --- Update Timers, Power & AI ---
    if G["state"] == "PLAY":
        G["time_ms"] += dt
        if G["lure_cd"] > 0: G["lure_cd"] = max(0, G["lure_cd"] - dt)

        # 1 in-game hour = 45 seconds (4.5 mins per night)
        if G["time_ms"] >= 270000:
            G["state"] = "WIN"; HUM.stop(); SFX["win"].play()

        # Power usage bars (1 base + doors + lights + camera)
        usage = 1 + int(G["doors"]["left"]) + int(G["doors"]["right"]) + int(G["lights"]["left"]) + int(G["lights"]["right"]) + int(G["cam_open"])
        G["power"] = max(0.0, G["power"] - usage * 0.14 * (dt / 1000.0))

        if G["power"] <= 0:
            G["state"] = "OUTAGE"; G["cam_open"] = False
            G["doors"] = {"left": False, "right": False}
            G["lights"] = {"left": False, "right": False}
            G["scare_tmr"] = 3500; HUM.stop(); SFX["power"].play()

        killer = update_animatronics(G["bots"], dt, G["doors"], SFX)
        if killer:
            G["state"] = "SCARE"; G["scare_bot"] = killer; G["cam_open"] = False
            HUM.stop(); SFX["scare"].play()

    elif G["state"] == "OUTAGE":
        G["scare_tmr"] -= dt
        if G["scare_tmr"] <= 0:
            G["state"] = "SCARE"; G["scare_bot"] = "bear"; SFX["scare"].play()

    # --- Render Screen ---
    scr.fill((12, 13, 18))

    if G["state"] == "SCARE":
        scr.fill((45, 5, 5) if (pygame.time.get_ticks() // 60) % 2 == 0 else (15, 0, 0))
        sp = pygame.transform.scale(SP[G["scare_bot"]], (360, 360))
        jx = SW//2 - 180 + random.randint(-18, 18)
        jy = SH//2 - 200 + random.randint(-18, 18)
        scr.blit(sp, (jx, jy))
        scr.blit(f_big.render("GAME OVER � PRESS R OR CLICK TO RETRY", True, (255, 230, 230)), (SW//2 - 390, SH - 110))
        pygame.display.flip(); continue

    if G["state"] == "WIN":
        scr.fill((15, 22, 35))
        t6 = f_big.render("6:00 AM � YOU SURVIVED!", True, (255, 220, 75))
        scr.blit(t6, t6.get_rect(center=(SW//2, SH//2 - 30)))
        sub = f_med.render(f"Click or Press R to start Night {G['night'] + 1}", True, (200, 220, 240))
        scr.blit(sub, sub.get_rect(center=(SW//2, SH//2 + 35)))
        pygame.display.flip(); continue

    # --- Either Security Office View OR CCTV Camera Tablet ---
    if not G["cam_open"]:
        # Office Desk & Monitor Props
        wall_col = (28, 30, 38) if G["state"] == "PLAY" else (8, 9, 12)
        pygame.draw.rect(scr, wall_col, (150, 70, SW - 300, SH - 160), border_radius=8)
        pygame.draw.rect(scr, (48, 42, 38), (220, SH - 220, SW - 440, 130), border_radius=6)
        # Pixel Fan on Desk
        pygame.draw.circle(scr, (70, 75, 85), (SW//2, SH - 250), 34, 4)
        ang = (pygame.time.get_ticks() // 25) % 4
        if ang % 2 == 0: pygame.draw.line(scr, (140, 150, 165), (SW//2 - 26, SH - 250), (SW//2 + 26, SH - 250), 5)
        else: pygame.draw.line(scr, (140, 150, 165), (SW//2, SH - 276), (SW//2, SH - 224), 5)

        # Left & Right Doorways
        for side, dx in [("left", 155), ("right", SW - 295)]:
            door_rect = pygame.Rect(dx, 110, 140, SH - 240)
            if G["doors"][side]:
                pygame.draw.rect(scr, (95, 105, 120), door_rect)
                for sy in range(130, SH - 140, 36):
                    pygame.draw.line(scr, (55, 60, 70), (dx, sy), (dx + 140, sy), 4)
            elif G["lights"][side]:
                pygame.draw.rect(scr, (190, 185, 145), door_rect)
                lurker = next((b for b in G["bots"] if b["at_door"] == side), None)
                if lurker:
                    scr.blit(SP[lurker["key"]], (dx + 5, SH//2 - 70))
            else:
                pygame.draw.rect(scr, (10, 10, 14), door_rect)

        # Wall Door & Light Control Panels
        if G["state"] == "PLAY":
            for side, bx in [("left", 35), ("right", SW - 135)]:
                d_col = (210, 55, 55) if G["doors"][side] else (65, 70, 82)
                l_col = (235, 215, 85) if G["lights"][side] else (65, 70, 82)
                pygame.draw.rect(scr, d_col, (bx, SH//2 - 60, 100, 55), border_radius=6)
                scr.blit(f_sm.render("DOOR", True, (255, 255, 255)), (bx + 24, SH//2 - 41))
                pygame.draw.rect(scr, l_col, (bx, SH//2 + 10, 100, 55), border_radius=6)
                scr.blit(f_sm.render("LIGHT", True, (20, 20, 25) if G["lights"][side] else (255, 255, 255)), (bx + 22, SH//2 + 29))
    else:
        # CCTV Camera Feed View
        cam_rect = pygame.Rect(60, 80, SW - 380, SH - 175)
        room_cols = [(34, 28, 46), (26, 36, 44), (36, 30, 32), (30, 36, 32)]
        pygame.draw.rect(scr, room_cols[G["cur_cam"]], cam_rect)
        pygame.draw.rect(scr, (180, 190, 200), cam_rect, 3)

        # Draw any Animatronics currently in this Camera Room
        present = [b for b in G["bots"] if not b["at_door"] and b["cam"] == G["cur_cam"]]
        for idx, b in enumerate(present):
            bx = cam_rect.centerx - 70 + (idx - len(present)//2) * 165
            by = cam_rect.centery - 70
            scr.blit(SP[b["key"]], (bx, by))
            scr.blit(f_sm.render(b["name"], True, (255, 120, 120)), (bx + 35, by + 145))

        # Static Scanlines & Recording Dot
        for sy in range(84, SH - 98, 12):
            if random.random() < 0.45:
                pygame.draw.line(scr, (65, 70, 80), (64, sy), (SW - 324, sy), 1)
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            pygame.draw.circle(scr, (230, 45, 45), (95, 112), 10)
        scr.blit(f_med.render(CAM_NAMES[G["cur_cam"]], True, (235, 240, 245)), (118, 100))

        # Camera Selector Buttons + Audio Lure Button
        for i, cname in enumerate(CAM_NAMES):
            bx, by = SW - 280, 140 + i * 58
            col = (55, 155, 115) if i == G["cur_cam"] else (52, 56, 68)
            pygame.draw.rect(scr, col, (bx, by, 230, 46), border_radius=6)
            scr.blit(f_sm.render(f"[{i+1}] {cname}", True, (255, 255, 255)), (bx + 12, by + 14))

        l_col = (60, 130, 210) if G["lure_cd"] <= 0 else (55, 58, 65)
        pygame.draw.rect(scr, l_col, (SW - 280, 400, 230, 50), border_radius=6)
        l_txt = "[F] PLAY AUDIO LURE" if G["lure_cd"] <= 0 else f"LURE RECHARGING ({G['lure_cd']//1000 + 1}s)"
        scr.blit(f_sm.render(l_txt, True, (255, 255, 255)), (SW - 266, 416))

    # --- Top HUD (Clock, Night & Power Meter) ---
    hr = int(G["time_ms"] // 45000)
    hr_str = "12 AM" if hr == 0 else f"{hr} AM"
    scr.blit(f_big.render(hr_str, True, (245, 245, 250)), (SW - 170, 20))
    scr.blit(f_sm.render(f"Night {G['night']}", True, (180, 185, 195)), (SW - 165, 62))

    p_col = (70, 220, 110) if G["power"] > 40 else ((240, 190, 50) if G["power"] > 15 else (235, 60, 60))
    scr.blit(f_med.render(f"Power: {int(G['power'])}%", True, p_col), (35, 24))
    usage = 1 + int(G["doors"]["left"]) + int(G["doors"]["right"]) + int(G["lights"]["left"]) + int(G["lights"]["right"]) + int(G["cam_open"])
    for u in range(usage):
        pygame.draw.rect(scr, p_col, (35 + u * 24, 54, 18, 14))

    # Bottom Camera Flip Bar
    if G["state"] == "PLAY":
        pygame.draw.rect(scr, (75, 82, 98), (SW//2 - 180, SH - 62, 360, 44), border_radius=8)
        pygame.draw.rect(scr, (180, 190, 210), (SW//2 - 180, SH - 62, 360, 44), 2, border_radius=8)
        scr.blit(f_med.render("[SPACE] TOGGLE CAMERAS", True, (255, 255, 255)), (SW//2 - 142, SH - 51))

    pygame.display.flip()
