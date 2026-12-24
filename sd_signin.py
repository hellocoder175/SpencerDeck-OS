import pygame
from sd_accounts import load_users, save_users, PARENTAL_PIN
from sd_qr import draw_qr_code

LINK_URL = "http://spencer.local:8090"

def run_signin_screen(screen, clock, W, H, TS):
    font_big = pygame.font.SysFont("sans", int(TS * 1.05), bold=True)
    font_med = pygame.font.SysFont("sans", int(TS * 0.66), bold=True)
    font_sm = pygame.font.SysFont("sans", int(TS * 0.48), bold=True)
    sel_idx, pw_input, err_msg, show_link = 0, "", "", False

    while True:
        clock.tick(30)
        users = load_users()
        sel_idx = min(sel_idx, len(users) - 1)
        cur = users[sel_idx]
        need_pw = bool(cur.get("password"))

        screen.fill((16, 18, 26))
        title = font_big.render("Who's playing SpencerDeck?", True, (245, 247, 252))
        screen.blit(title, (W // 2 - title.get_width() // 2, int(H * 0.08)))

        card_w, card_h = min(190, (W - 140) // max(1, len(users))), int(H * 0.28)
        total_w = len(users) * card_w + (len(users) - 1) * 24
        start_x, cy = W // 2 - total_w // 2, int(H * 0.24)
        card_rects = []

        if not show_link:
            for i, u in enumerate(users):
                r = pygame.Rect(start_x + i * (card_w + 24), cy, card_w, card_h)
                card_rects.append(r)
                col = tuple(u.get("color", [230, 55, 70]))
                pygame.draw.rect(screen, (30, 34, 46), r, border_radius=14)
                if i == sel_idx:
                    pygame.draw.rect(screen, (0, 225, 210), r.inflate(8, 8), 4, border_radius=16)
                pygame.draw.circle(screen, col, (r.centerx, r.y + int(card_h * 0.40)), int(card_h * 0.24))
                ini = font_big.render(u["name"][:1].upper(), True, (255, 255, 255))
                screen.blit(ini, (r.centerx - ini.get_width() // 2, r.y + int(card_h * 0.40) - ini.get_height() // 2))
                nm = font_med.render(f"{u['name']} ({u['age']}+)", True, (240, 242, 248))
                screen.blit(nm, (r.centerx - nm.get_width() // 2, r.bottom - int(card_h * 0.25)))

            box_y = int(H * 0.58)
            if need_pw:
                pbox = pygame.Rect(W // 2 - 170, box_y, 340, 46)
                pygame.draw.rect(screen, (34, 38, 52), pbox, border_radius=10)
                pygame.draw.rect(screen, (95, 105, 130), pbox, 2, border_radius=10)
                masked = "*" * len(pw_input) if pw_input else "Enter Password..."
                ptxt = font_med.render(masked, True, (255, 255, 255) if pw_input else (130, 140, 160))
                screen.blit(ptxt, (pbox.x + 16, pbox.centery - ptxt.get_height() // 2))
            else:
                ok_lbl = font_med.render(f"Press [ENTER] or Click to Sign In as {cur['name']}", True, (110, 245, 175))
                screen.blit(ok_lbl, (W // 2 - ok_lbl.get_width() // 2, box_y + 10))
            if err_msg:
                el = font_sm.render(err_msg, True, (255, 110, 115))
                screen.blit(el, (W // 2 - el.get_width() // 2, box_y + 54))

        btn_y = int(H * 0.78)
        link_btn = pygame.Rect(W // 2 - 330, btn_y, 360, 44)
        del_btn = pygame.Rect(W // 2 + 50, btn_y, 280, 44)
        pygame.draw.rect(screen, (42, 50, 72), link_btn, border_radius=10)
        pygame.draw.rect(screen, (165, 42, 52) if len(users) > 1 else (55, 55, 65), del_btn, border_radius=10)
        ltxt = font_sm.render("Link / Add Account [L]", True, (110, 215, 255))
        dtxt = font_sm.render(f"Delete {cur['name']} [DEL]", True, (255, 230, 230))
        screen.blit(ltxt, (link_btn.centerx - ltxt.get_width() // 2, link_btn.centery - ltxt.get_height() // 2))
        screen.blit(dtxt, (del_btn.centerx - dtxt.get_width() // 2, del_btn.centery - dtxt.get_height() // 2))

        if show_link:
            modal = pygame.Rect(W // 2 - 240, int(H * 0.18), 480, int(H * 0.56))
            pygame.draw.rect(screen, (24, 28, 42), modal, border_radius=16)
            pygame.draw.rect(screen, (0, 225, 210), modal, 3, border_radius=16)
            m1 = font_med.render("Scan with iPhone Camera", True, (255, 255, 255))
            m2 = font_sm.render(LINK_URL, True, (110, 245, 175))
            m3 = font_sm.render("Press [L] or Click anywhere to close", True, (175, 185, 205))
            screen.blit(m1, (modal.centerx - m1.get_width() // 2, modal.y + 18))
            screen.blit(m2, (modal.centerx - m2.get_width() // 2, modal.y + 52))
            qr_sz = int(modal.height * 0.54)
            draw_qr_code(screen, LINK_URL, modal.centerx, modal.centery + 12, qr_sz)
            screen.blit(m3, (modal.centerx - m3.get_width() // 2, modal.bottom - 34))

        def try_delete():
            nonlocal sel_idx, pw_input, err_msg
            if len(users) <= 1: err_msg = "Cannot delete the last profile!"
            elif not need_pw or pw_input in (cur["password"], PARENTAL_PIN):
                users.pop(sel_idx); save_users(users); sel_idx = 0; pw_input = ""; err_msg = "Profile deleted!"
            else: err_msg = "Enter password or PIN (0000) first, then click Delete."

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: return None
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_l: show_link = not show_link
                elif show_link and ev.key == pygame.K_ESCAPE: show_link = False
                elif ev.key == pygame.K_DELETE: try_delete()
                elif ev.key == pygame.K_LEFT: sel_idx = (sel_idx - 1) % len(users); pw_input = ""; err_msg = ""
                elif ev.key == pygame.K_RIGHT: sel_idx = (sel_idx + 1) % len(users); pw_input = ""; err_msg = ""
                elif ev.key == pygame.K_BACKSPACE: pw_input = pw_input[:-1]
                elif ev.key == pygame.K_RETURN:
                    if not need_pw or pw_input == cur["password"]: return cur
                    err_msg = "Wrong password! Try again."; pw_input = ""
                elif need_pw and ev.unicode.isprintable() and len(pw_input) < 20: pw_input += ev.unicode
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if show_link: show_link = False
                elif link_btn.collidepoint(ev.pos): show_link = True
                elif del_btn.collidepoint(ev.pos): try_delete()
                else:
                    for i, r in enumerate(card_rects):
                        if r.collidepoint(ev.pos):
                            if sel_idx == i and (not need_pw or pw_input == cur["password"]): return cur
                            sel_idx = i; pw_input = ""; err_msg = ""
        pygame.display.flip()
