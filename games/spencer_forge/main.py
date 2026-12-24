import copy
import pygame
from forge_assets import PALETTE, BEHAVIORS, SKETCH_PENS, make_default_entities, make_preset_sprite, auto_polish_grid, render_sprite, compile_sketch_to_grid
from forge_bob_coder import DEFAULT_CONFIG, GENRES, THEMES, bob_process_prompt, sync_code_from_config, inject_custom_snippet
from forge_exporter import run_playable_game, export_to_spencerdeck

COLS, ROWS = 24, 14
TABS = ["Map Grid", "Pixel Art", "Sketch-to-Game", "Bob Coder"]

def make_starter_grid():
    g = [["empty" for _ in range(COLS)] for _ in range(ROWS)]
    for c in range(COLS): g[ROWS - 1][c] = "wall"
    for c in range(7, 12): g[ROWS - 4][c] = "wall"
    g[ROWS - 2][2] = "player"
    g[ROWS - 2][5] = "blaster"
    g[ROWS - 2][9] = "spring"
    g[ROWS - 5][9] = "key"
    g[ROWS - 2][14] = "enemy"
    g[ROWS - 2][18] = "door"
    g[ROWS - 2][COLS - 2] = "goal"
    return g

def main():
    pygame.init()
    info = pygame.display.Info()
    screen = pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN)
    pygame.mouse.set_visible(True)
    pygame.event.set_grab(False)
    clock = pygame.time.Clock()

    f_hdr = pygame.font.SysFont("dejavusans", 18, bold=True)
    f_sm = pygame.font.SysFont("dejavusans", 14, bold=True)
    f_code = pygame.font.SysFont("dejavusansmono", 14)

    tab_idx = 0
    grid = make_starter_grid()
    entities = make_default_entities()
    cfg = copy.deepcopy(DEFAULT_CONFIG)

    sel_eid = "wall"
    art_color = 7
    sketch_pen = 0
    strokes, cur_stroke = [], None

    creating_thing = False
    new_name = ""
    new_beh_idx = 2

    bob_prompt = ""
    bob_reply = "Tell Bob what to add or press [N] to invent your own custom Thing!"
    toast, toast_t = "[Tab] Next Thing | [N] New Thing | [P] Play | [E] Export | [ESC] Exit", 5.0

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        if toast_t > 0: toast_t -= dt
        W, H = screen.get_size()
        eids = list(entities.keys())
        if sel_eid not in entities: sel_eid = eids[0]

        tab_rects = [pygame.Rect(16 + i * 160, 8, 150, 36) for i in range(len(TABS))]
        btn_play = pygame.Rect(W - 224, 8, 98, 36)
        btn_exp = pygame.Rect(W - 116, 8, 102, 36)

        cell = min((W - 80) // COLS, (H - 145) // ROWS)
        gx0, gy0 = (W - cell * COLS) // 2, 60
        sketch_rect = pygame.Rect(60, 95, W - 120, H - 155)
        px_sz = min(22, (H - 175) // 16)
        ax0, ay0 = 80, 115

        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            elif event.type == pygame.KEYDOWN:
                if creating_thing:
                    if event.key == pygame.K_ESCAPE: creating_thing = False
                    elif event.key == pygame.K_TAB: new_beh_idx = (new_beh_idx + 1) % len(BEHAVIORS)
                    elif event.key == pygame.K_BACKSPACE: new_name = new_name[:-1]
                    elif event.key == pygame.K_RETURN and new_name.strip():
                        beh = BEHAVIORS[new_beh_idx]["id"]
                        cid = f"custom_{len(entities) + 1}"
                        entities[cid] = {"id": cid, "name": new_name.strip()[:14], "behavior": beh, "sprite": make_preset_sprite(beh)}
                        sel_eid = cid
                        creating_thing = False
                        toast, toast_t = f"Created '{new_name.strip()}' ({BEHAVIORS[new_beh_idx]['label']})!", 3.5
                    elif event.unicode and event.unicode.isprintable() and len(new_name) < 14:
                        new_name += event.unicode
                    continue

                if tab_idx == 3:
                    if event.key == pygame.K_ESCAPE: running = False
                    elif event.key == pygame.K_RETURN and bob_prompt.strip():
                        bob_reply = bob_process_prompt(bob_prompt, cfg); bob_prompt = ""
                    elif event.key == pygame.K_BACKSPACE: bob_prompt = bob_prompt[:-1]
                    elif event.unicode and event.unicode.isprintable(): bob_prompt += event.unicode
                    continue

                if event.key == pygame.K_ESCAPE: running = False
                elif event.key == pygame.K_n: creating_thing = True; new_name = ""; new_beh_idx = 2
                elif event.key == pygame.K_TAB:
                    if tab_idx in (0, 1): sel_eid = eids[(eids.index(sel_eid) + 1) % len(eids)]
                    elif tab_idx == 2: sketch_pen = (sketch_pen + 1) % len(SKETCH_PENS)
                elif event.key == pygame.K_o and tab_idx == 1:
                    entities[sel_eid]["sprite"] = auto_polish_grid(entities[sel_eid]["sprite"])
                    toast, toast_t = "Auto-outlined sprite!", 2.0
                elif event.key == pygame.K_b and tab_idx == 2:
                    grid, toast = compile_sketch_to_grid(strokes, COLS, ROWS, sketch_rect)
                    toast_t = 3.5; tab_idx = 0
                elif event.key == pygame.K_p: run_playable_game(grid, entities, cfg, standalone=False)
                elif event.key == pygame.K_e: toast, toast_t = export_to_spencerdeck(grid, entities, cfg), 4.0
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4): tab_idx = event.key - pygame.K_1
            elif event.type == pygame.MOUSEBUTTONDOWN and not creating_thing:
                pos = event.pos
                if btn_play.collidepoint(pos):
                    run_playable_game(grid, entities, cfg, standalone=False)
                elif btn_exp.collidepoint(pos):
                    toast, toast_t = export_to_spencerdeck(grid, entities, cfg), 4.0
                else:
                    for i, tr in enumerate(tab_rects):
                        if tr.collidepoint(pos):
                            tab_idx = i

                if tab_idx in (0, 1):
                    for i, eid in enumerate(eids):
                        if pygame.Rect(24 + i * 96, H - 52, 90, 38).collidepoint(pos):
                            sel_eid = eid
                    if pygame.Rect(W - 125, H - 52, 105, 38).collidepoint(pos):
                        creating_thing = True
                        new_name = ""
                        new_beh_idx = 2

                if tab_idx == 1:
                    for i in range(len(PALETTE)):
                        if pygame.Rect(ax0 + 16 * px_sz + 36, ay0 + i * 28, 84, 24).collidepoint(pos):
                            art_color = i
                    if pygame.Rect(ax0 + 16 * px_sz + 140, ay0, 140, 38).collidepoint(pos):
                        entities[sel_eid]["sprite"] = auto_polish_grid(entities[sel_eid]["sprite"])
                        toast, toast_t = "Auto-outlined sprite!", 2.0
                elif tab_idx == 2:
                    for i, pen in enumerate(SKETCH_PENS):
                        if pygame.Rect(40 + i * 115, 56, 108, 30).collidepoint(pos):
                            sketch_pen = i
                    if pygame.Rect(W - 255, 56, 95, 30).collidepoint(pos):
                        strokes.clear()
                    elif pygame.Rect(W - 150, 56, 115, 30).collidepoint(pos):
                        grid, toast = compile_sketch_to_grid(strokes, COLS, ROWS, sketch_rect)
                        toast_t = 3.5
                        tab_idx = 0
                    elif sketch_rect.collidepoint(pos) and event.button == 1:
                        cur_stroke = {"kind": SKETCH_PENS[sketch_pen]["id"], "color": SKETCH_PENS[sketch_pen]["color"], "points": [pos]}
                elif tab_idx == 3:
                    if pygame.Rect(40, 155, 175, 34).collidepoint(pos):
                        cfg["genre"] = GENRES[(GENRES.index(cfg["genre"]) + 1) % len(GENRES)]
                        sync_code_from_config(cfg)
                    elif pygame.Rect(225, 155, 175, 34).collidepoint(pos):
                        cfg["theme"] = THEMES[(THEMES.index(cfg["theme"]) + 1) % len(THEMES)]
                        sync_code_from_config(cfg)
                    elif pygame.Rect(410, 155, 150, 34).collidepoint(pos):
                        cfg["double_jump"] = not cfg["double_jump"]
                        sync_code_from_config(cfg)
                    elif pygame.Rect(570, 155, 150, 34).collidepoint(pos):
                        cfg["laser_blaster"] = not cfg["laser_blaster"]
                        sync_code_from_config(cfg)
                    elif pygame.Rect(40, 200, 165, 32).collidepoint(pos):
                        inject_custom_snippet(cfg, "rainbow")
                    elif pygame.Rect(215, 200, 165, 32).collidepoint(pos):
                        inject_custom_snippet(cfg, "magnet")
                    elif pygame.Rect(390, 200, 165, 32).collidepoint(pos):
                        inject_custom_snippet(cfg, "bouncy")

            elif event.type == pygame.MOUSEBUTTONUP and cur_stroke:
                strokes.append(cur_stroke)
                cur_stroke = None

        mbuttons = pygame.mouse.get_pressed()
        mpos = pygame.mouse.get_pos()
        if not creating_thing and (mbuttons[0] or mbuttons[2]):
            if tab_idx == 0:
                c, r = (mpos[0] - gx0) // cell, (mpos[1] - gy0) // cell
                if 0 <= r < ROWS and 0 <= c < COLS:
                    if mbuttons[2]:
                        grid[r][c] = "empty"
                    else:
                        if entities[sel_eid]["behavior"] in ("player", "goal"):
                            for rr in range(ROWS):
                                for cc in range(COLS):
                                    if grid[rr][cc] == sel_eid:
                                        grid[rr][cc] = "empty"
                        grid[r][c] = sel_eid
            elif tab_idx == 1:
                px, py = (mpos[0] - ax0) // px_sz, (mpos[1] - ay0) // px_sz
                if 0 <= px < 16 and 0 <= py < 16:
                    entities[sel_eid]["sprite"][py][px] = 0 if mbuttons[2] else art_color
            elif tab_idx == 2 and cur_stroke and sketch_rect.collidepoint(mpos):
                cur_stroke["points"].append(mpos)
        screen.fill((20, 24, 32))
        pygame.draw.rect(screen, (30, 35, 46), (0, 0, W, 50))
        for i, tname in enumerate(TABS):
            r = tab_rects[i]
            act = (i == tab_idx)
            pygame.draw.rect(screen, (0, 195, 227) if act else (44, 50, 64), r, border_radius=8)
            lbl = f_sm.render(f"[{i+1}] {tname}", True, (15, 18, 24) if act else (240, 244, 248))
            screen.blit(lbl, (r.centerx - lbl.get_width() // 2, r.centery - lbl.get_height() // 2))

        pygame.draw.rect(screen, (65, 200, 110), btn_play, border_radius=8)
        screen.blit(f_sm.render("[P] PLAY", True, (15, 20, 18)), (btn_play.x + 16, btn_play.y + 10))
        pygame.draw.rect(screen, (235, 65, 85), btn_exp, border_radius=8)
        screen.blit(f_sm.render("[E] EXPORT", True, (255, 255, 255)), (btn_exp.x + 12, btn_exp.y + 10))

        if tab_idx in (0, 1):
            for i, eid in enumerate(eids):
                br = pygame.Rect(24 + i * 96, H - 52, 90, 38)
                if br.right > W - 135:
                    break
                act = (sel_eid == eid)
                pygame.draw.rect(screen, (0, 210, 240) if act else (42, 48, 62), br, border_radius=8)
                screen.blit(render_sprite(entities[eid]["sprite"], 24), (br.x + 6, br.y + 7))
                screen.blit(f_sm.render(entities[eid]["name"][:7], True, (15, 18, 24) if act else (245, 245, 250)), (br.x + 34, br.y + 11))
            nb = pygame.Rect(W - 125, H - 52, 105, 38)
            pygame.draw.rect(screen, (250, 185, 45), nb, border_radius=8)
            screen.blit(f_sm.render("[N] +THING", True, (15, 18, 24)), (nb.x + 12, nb.y + 11))

        if tab_idx == 0:
            tex_p = {eid: render_sprite(entities[eid]["sprite"], cell) for eid in eids}
            for r in range(ROWS):
                for c in range(COLS):
                    rect = pygame.Rect(gx0 + c * cell, gy0 + r * cell, cell, cell)
                    pygame.draw.rect(screen, (30, 36, 48), rect, width=1)
                    t = grid[r][c]
                    if t in tex_p:
                        screen.blit(tex_p[t], rect.topleft)

        elif tab_idx == 1:
            ed = entities[sel_eid]
            screen.blit(f_hdr.render(f"Editing: {ed['name']}  ({ed['behavior']})", True, (0, 210, 240)), (80, 68))
            for y in range(16):
                for x in range(16):
                    pr = pygame.Rect(ax0 + x * px_sz, ay0 + y * px_sz, px_sz, px_sz)
                    cidx = ed["sprite"][y][x]
                    pygame.draw.rect(screen, PALETTE[cidx][:3] if cidx > 0 else (28, 32, 42), pr)
                    pygame.draw.rect(screen, (45, 52, 66), pr, width=1)
            for i, col in enumerate(PALETTE):
                cr = pygame.Rect(ax0 + 16 * px_sz + 36, ay0 + i * 28, 84, 24)
                pygame.draw.rect(screen, col[:3] if i > 0 else (28, 32, 42), cr, border_radius=5)
                if i == art_color:
                    pygame.draw.rect(screen, (255, 255, 255), cr, width=2, border_radius=5)
                if i == 0:
                    screen.blit(f_sm.render("ERASE", True, (200, 200, 210)), (cr.x + 18, cr.y + 4))
            pol_r = pygame.Rect(ax0 + 16 * px_sz + 140, ay0, 140, 38)
            pygame.draw.rect(screen, (250, 185, 45), pol_r, border_radius=8)
            screen.blit(f_sm.render("[O] Outline", True, (20, 22, 28)), (pol_r.x + 26, pol_r.y + 10))
            screen.blit(render_sprite(ed["sprite"], 96), (ax0 + 16 * px_sz + 162, ay0 + 60))

        elif tab_idx == 2:
            for i, pen in enumerate(SKETCH_PENS):
                pr = pygame.Rect(40 + i * 115, 56, 108, 30)
                pygame.draw.rect(screen, pen["color"], pr, border_radius=6)
                if i == sketch_pen:
                    pygame.draw.rect(screen, (255, 255, 255), pr.inflate(4, 4), width=2, border_radius=8)
                screen.blit(f_sm.render(pen["name"][:11], True, (15, 18, 24)), (pr.x + 6, pr.y + 7))
            pygame.draw.rect(screen, (60, 68, 84), (W - 255, 56, 95, 30), border_radius=6)
            screen.blit(f_sm.render("Clear", True, (255, 255, 255)), (W - 228, 63))
            pygame.draw.rect(screen, (0, 210, 240), (W - 150, 56, 115, 30), border_radius=6)
            screen.blit(f_sm.render("[B] Build!", True, (15, 18, 24)), (W - 130, 63))
            pygame.draw.rect(screen, (14, 38, 72), sketch_rect, border_radius=12)
            pygame.draw.rect(screen, (0, 210, 240), sketch_rect, width=2, border_radius=12)
            for st in strokes + ([cur_stroke] if cur_stroke else []):
                if len(st["points"]) > 1:
                    pygame.draw.lines(screen, st["color"], False, st["points"], 6)
                elif st["points"]:
                    pygame.draw.circle(screen, st["color"], st["points"][0], 5)

        elif tab_idx == 3:
            pygame.draw.rect(screen, (32, 38, 50), (40, 62, W - 80, 40), border_radius=8)
            screen.blit(f_sm.render(f"Ask Bob > {bob_prompt}_", True, (0, 210, 240)), (54, 73))
            screen.blit(f_sm.render(bob_reply, True, (250, 220, 85)), (44, 114))
            toggles = [
                (pygame.Rect(40, 155, 175, 34), f"Genre: {cfg['genre'].upper()}"),
                (pygame.Rect(225, 155, 175, 34), f"Theme: {cfg['theme']}"),
                (pygame.Rect(410, 155, 150, 34), f"2x Jump: {'ON' if cfg['double_jump'] else 'OFF'}"),
                (pygame.Rect(570, 155, 150, 34), f"Lasers: {'ON' if cfg['laser_blaster'] else 'OFF'}"),
            ]
            for tr, label in toggles:
                pygame.draw.rect(screen, (45, 54, 72), tr, border_radius=8)
                screen.blit(f_sm.render(label, True, (245, 248, 255)), (tr.x + 12, tr.y + 9))
            for i, (sid, slbl) in enumerate([("rainbow", "+Rainbow Aura"), ("magnet", "+Coin Magnet"), ("bouncy", "+Super Bounce")]):
                sr = pygame.Rect(40 + i * 175, 200, 165, 32)
                pygame.draw.rect(screen, (65, 185, 105), sr, border_radius=8)
                screen.blit(f_sm.render(slbl, True, (15, 20, 18)), (sr.x + 14, sr.y + 8))
            pygame.draw.rect(screen, (28, 33, 44), (40, 248, (W - 100) // 2, H - 295), border_radius=10)
            screen.blit(f_hdr.render("Active Nodon Nodes", True, (0, 210, 240)), (56, 260))
            for i, nd in enumerate(cfg["nodons"]):
                ny = 296 + i * 38
                pygame.draw.rect(screen, (44, 52, 68), (56, ny, (W - 140) // 2, 30), border_radius=6)
                screen.blit(f_sm.render(f"[{nd['in']}] -> {nd['logic']} -> [{nd['out']}]", True, (240, 244, 248)), (66, ny + 7))
            cx_box = 60 + (W - 100) // 2
            pygame.draw.rect(screen, (16, 20, 28), (cx_box, 248, (W - 100) // 2, H - 295), border_radius=10)
            screen.blit(f_hdr.render("Generated Python Code", True, (65, 225, 130)), (cx_box + 16, 260))
            for i, line in enumerate(cfg["custom_code"].splitlines()[:12]):
                screen.blit(f_code.render(line[:54], True, (225, 232, 242)), (cx_box + 16, 296 + i * 22))

        if creating_thing:
            ov = pygame.Surface((W, H), pygame.SRCALPHA); ov.fill((0, 0, 0, 195)); screen.blit(ov, (0, 0))
            box = pygame.Rect(W // 2 - 220, H // 2 - 125, 440, 250)
            pygame.draw.rect(screen, (30, 35, 46), box, border_radius=16)
            pygame.draw.rect(screen, (250, 185, 45), box, width=3, border_radius=16)
            screen.blit(f_hdr.render("Invent New Custom Thing", True, (250, 185, 45)), (box.x + 24, box.y + 20))
            screen.blit(f_sm.render(f"Name: {new_name}_", True, (255, 255, 255)), (box.x + 24, box.y + 68))
            screen.blit(f_sm.render(f"Behavior [TAB]: {BEHAVIORS[new_beh_idx]['label']}", True, (0, 210, 240)), (box.x + 24, box.y + 112))
            screen.blit(f_sm.render("[ENTER] Create & Edit Pixel Art   |   [ESC] Cancel", True, (160, 170, 185)), (box.x + 24, box.y + 185))

        if toast_t > 0:
            ts = f_sm.render(toast, True, (255, 220, 75))
            screen.blit(ts, (W // 2 - ts.get_width() // 2, H - 74))
        pygame.display.flip()
    pygame.quit()

if __name__ == "__main__":
    main()
