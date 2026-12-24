import random, pygame
from settings import TILE_SIZE as T, VIEW_W as VW, VIEW_H as VH, GRID_W as W, GRID_H as H, HUD_H as HUD, CLASSES, THEMES, GEAR_POOL, load_best, save_best
from assets import init_audio, build_assets
from world import make_map, astar, update_fov
from ai import run_ai_turns, talk_reply

init_audio()
SFX, BGM, SP, HSPR = build_assets()
BGM.play(-1)

scr = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
SW, SH = scr.get_size(); GW, GH = VW*T, VH*T+HUD; OX, OY = (SW-GW)//2, (SH-GH)//2
clk, fnt = pygame.time.Clock(), pygame.font.SysFont(None, 21)
best, ci, mute = load_best(), 0, False

def make_ally(apos):
    return {"pos": apos, "hp": 25, "mode": "HUNT", "heals": 2, "scout_target": None, "callout": "", "found_stairs": False}

def start(c):
    nm, _, b_hp, b_atk, mw, wd = CLASSES[c]
    g, pl, apos, spos, ens, its, st, locks, traps, secs, exp = make_map(1); rad = 5 if nm == "Rogue" else 4
    eq = {"wep": ("wep", "Rusty Dagger", 2, "none", "+2 ATK"), "arm": ("arm", "Cloth Tunic", 0, "none", "0 DEF"), "art": None}
    bag = [("pot", "Health Potion", 8, "heal", "Restores +8 HP")]
    return 1, g, pl, make_ally(apos), spos, ens, its, st, locks, traps, secs, exp, update_fov(pl, exp, rad), b_hp, b_hp, b_atk, 12, 12, bag, eq, 0, 15, mw, mw, wd, 0, None, [], 0, rad, 1, 0, False, False, False, None, False, ""

dep, g, pl, ally, shop, ens, its, st, locks, traps, secs, exp, vis, hp, base_mhp, base_atk, mp, mmp, bag, eq, keys, gold, wand, mwand, wdmg, wcd, fx, path, tmr, rad, lvl, xp, shop_open, inv_open, book, arm, talk, msg = start(ci)

def stats():
    mhp = base_mhp + (6 if eq["arm"][3] == "dragon" else 0) + (8 if eq["art"] and eq["art"][3] == "might" else 0)
    return mhp, base_atk + eq["wep"][2], eq["arm"][2], (65 if (eq["art"] and eq["art"][3] == "haste") else 120)

def get_cam():
    return max(0, min(W - VW, pl[0] - VW // 2)), max(0, min(H - VH, pl[1] - VH // 2))

def search_area():
    global vis
    found = 0
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            nx, ny = pl[0] + dx, pl[1] + dy
            if (nx, ny) in traps and not traps[(nx, ny)]["revealed"]:
                traps[(nx, ny)]["revealed"] = True; found += 1
            if (nx, ny) in secs:
                secs.remove((nx, ny)); g[ny][nx] = "."; found += 2
    vis = update_fov(pl, exp, rad)
    SFX["alert" if found else "step"].play()
    ally["callout"] = f"Search revealed {found} hidden secret(s)!" if found else "Searched nearby�nothing hidden here."

def summon_piper():
    global fx, vis
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            nx, ny = pl[0] + dx, pl[1] + dy
            if (dx or dy) and 0 <= nx < W and 0 <= ny < H and g[ny][nx] == "." and not any(f["pos"] == (nx, ny) for f in ens):
                fx = (ally["pos"], (nx, ny), 14, (60, 235, 210)); ally["pos"] = (nx, ny)
                ally["mode"], ally["scout_target"] = "FOLLOW", None; ally["callout"] = "Piper: 'Summoned and ready!'"
                vis |= update_fov(ally["pos"], exp, 4); SFX["spell"].play(); return

def gain_xp(foe):
    global lvl, xp, base_mhp, hp, base_atk, mmp, mp, gold
    xp += (15 if foe["role"] == "boss" else 4)
    its.append({"pos": foe["pos"], "t": "gold", "amt": (25 if foe["role"] == "boss" else random.randint(3, 7))})
    while xp >= lvl * 10: xp -= lvl*10; lvl += 1; base_mhp += 4; hp = min(stats()[0], hp+6); base_atk += 1; mmp += 2; mp = mmp; SFX["lvl"].play()

def resolve_ai():
    global hp
    mhp, _, dfn, _ = stats()
    raw_hp = run_ai_turns(pl, hp, mhp, g, ens, ally, vis, exp, its, st, traps, secs, SFX, gain_xp)
    dmg = max(0, hp - raw_hp)
    if dmg > 0:
        hp = max(0, hp - max(0, dmg - dfn))
        if eq["art"] and eq["art"][3] == "thorns":
            for f in list(ens):
                if max(abs(f["pos"][0]-pl[0]), abs(f["pos"][1]-pl[1])) == 1:
                    f["hp"] -= 2
                    if f["hp"] <= 0: gain_xp(f); ens.remove(f)

def buy_shop(idx):
    global gold, keys, mp
    if idx == 1 and gold >= 12 and len(bag) < 12:
        gold -= 12; bag.append(("pot", "Health Potion", 8, "heal", "Restores +8 HP")); SFX["coin"].play()
    elif idx == 2 and gold >= 15:
        gold -= 15; keys += 1; SFX["coin"].play()
    elif idx == 3 and gold >= 10:
        gold -= 10; mp = mmp; SFX["coin"].play()
    elif idx == 4 and gold >= 25 and len(bag) < 12:
        gold -= 25; g_item = random.choice(GEAR_POOL); bag.append(g_item); ally["callout"] = f"Bought {g_item[1]}!"; SFX["coin"].play()

def use_bag_slot(idx):
    global hp, bag, eq
    if not (0 <= idx < len(bag)): return
    item = bag.pop(idx); SFX["pick"].play()
    if item[0] == "pot":
        mhp = stats()[0]
        if hp < mhp: hp = min(mhp, hp + 8)
        else: bag.insert(idx, item)
    else:
        old = eq[item[0]]; eq[item[0]] = item
        if old: bag.insert(idx, old)
        hp = min(stats()[0], hp)

def melee_hit(foe):
    global hp, fx
    mhp, atk, _, _ = stats()
    foe["hp"] -= atk; SFX["hit"].play()
    ab = eq["wep"][3]
    if ab == "lifesteal": hp = min(mhp, hp + 2)
    elif ab == "frost": foe["frozen"] = 2
    elif ab == "shock":
        for other in list(ens):
            if other != foe and max(abs(other["pos"][0]-foe["pos"][0]), abs(other["pos"][1]-foe["pos"][1])) <= 2:
                other["hp"] -= 3; fx = (foe["pos"], other["pos"], 10, (120, 220, 255))
                if other["hp"] <= 0: gain_xp(other); ens.remove(other)
    if foe["hp"] <= 0: gain_xp(foe); ens.remove(foe)
    resolve_ai()

def descend():
    global dep, best, g, pl, ally, shop, ens, its, st, locks, traps, secs, exp, vis, hp, mp, path
    dep += 1; best = save_best(dep); hp = min(stats()[0], hp+4); mp = min(mmp, mp+4); path.clear(); SFX["pick"].play()
    g, pl, apos, shop, ens, its, st, locks, traps, secs, exp = make_map(dep); ally = make_ally(apos); vis = update_fov(pl, exp, rad)

def cast(sp, tgt=None):
    global mp, pl, vis, hp, fx, book, arm
    if sp == 1 and mp >= 4 and tgt:
        mp -= 4; SFX["spell"].play(); fx = (pl, tgt, 14, (255, 130, 40))
        for f in list(ens):
            if max(abs(f["pos"][0]-tgt[0]), abs(f["pos"][1]-tgt[1])) <= 1:
                f["hp"] -= 10
                if f["hp"] <= 0: gain_xp(f); ens.remove(f)
        resolve_ai()
    elif sp == 2 and mp >= 3:
        mp -= 3; SFX["spell"].play(); fx = (pl, pl, 14, (100, 220, 255))
        for f in ens:
            if f["pos"] in vis: f["frozen"] = 3
        resolve_ai()
    elif sp == 3 and mp >= 2 and tgt and tgt in exp and g[tgt[1]][tgt[0]] == "." and not any(f["pos"] == tgt for f in ens) and tgt not in locks:
        mp -= 2; SFX["spell"].play(); fx = (pl, tgt, 14, (190, 110, 255)); pl = tgt; vis = update_fov(pl, exp, rad); path.clear()
    book, arm = False, None
while True:
    tmr += clk.tick(60); cx, cy = get_cam(); mhp, atk, dfn, spd = stats()
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_q)): pygame.quit(); raise SystemExit
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_r: dep, g, pl, ally, shop, ens, its, st, locks, traps, secs, exp, vis, hp, base_mhp, base_atk, mp, mmp, bag, eq, keys, gold, wand, mwand, wdmg, wcd, fx, path, tmr, rad, lvl, xp, shop_open, inv_open, book, arm, talk, msg = start(ci)
            elif e.key == pygame.K_c: ci = (ci+1)%3; dep, g, pl, ally, shop, ens, its, st, locks, traps, secs, exp, vis, hp, base_mhp, base_atk, mp, mmp, bag, eq, keys, gold, wand, mwand, wdmg, wcd, fx, path, tmr, rad, lvl, xp, shop_open, inv_open, book, arm, talk, msg = start(ci)
            elif e.key == pygame.K_m: mute = not mute; pygame.mixer.pause() if mute else pygame.mixer.unpause()
            elif e.key == pygame.K_f and hp > 0: search_area()
            elif e.key == pygame.K_p and hp > 0: summon_piper()
            elif e.key == pygame.K_i and hp > 0: inv_open, shop_open, book, talk, arm = not inv_open, False, False, False, None
            elif e.key == pygame.K_b and hp > 0: book, shop_open, inv_open, talk, arm = not book, False, False, False, None
            elif e.key == pygame.K_s and hp > 0 and max(abs(pl[0]-shop[0]), abs(pl[1]-shop[1])) <= 2: shop_open, inv_open, book, talk = not shop_open, False, False, False; SFX["talk"].play()
            elif e.key == pygame.K_t and hp > 0: talk, shop_open, inv_open, book = not talk, False, False, False; SFX["talk"].play(); msg = f"Piper ({ally['mode']}): 'What's our next move?'"
            elif shop_open and e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4): buy_shop({pygame.K_1:1, pygame.K_2:2, pygame.K_3:3, pygame.K_4:4}[e.key])
            elif inv_open and pygame.K_1 <= e.key <= pygame.K_9: use_bag_slot(e.key - pygame.K_1)
            elif talk and e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                res = talk_reply({pygame.K_1:1, pygame.K_2:2, pygame.K_3:3, pygame.K_4:4}[e.key], ally, dep, hp, mhp, keys > 0); SFX["talk"].play()
                if res == "HEAL": hp = min(mhp, hp+8); msg = "Piper: 'Drink this herbal salve!' (+8 HP)"
                else: msg = res
            elif book and e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                ch = {pygame.K_1:1, pygame.K_2:2, pygame.K_3:3}[e.key]
                if ch == 2: cast(2)
                else: arm, book = ch, False
            elif e.key in (pygame.K_PERIOD, pygame.K_RETURN) and pl == st and st not in locks and hp > 0: descend()

        if e.type == pygame.MOUSEBUTTONDOWN and hp > 0:
            mx, my = e.pos[0]-OX, e.pos[1]-OY
            if my >= VH*T:
                if e.button == 1 and 275 <= mx <= 355: inv_open, shop_open, book, talk, arm = not inv_open, False, False, False, None
                elif e.button == 1 and 363 <= mx <= 448: book, shop_open, inv_open, talk, arm = not book, False, False, False, None
                elif e.button == 1 and 456 <= mx <= 532: talk, shop_open, inv_open, book = not talk, False, False, False; SFX["talk"].play(); msg = f"Piper ({ally['mode']}): 'Ready when you are!'"
                elif e.button == 1 and 640 <= mx <= 725 and pl == st and st not in locks: descend()
                continue
            if inv_open:
                if e.button == 1 and 90 <= mx <= 740 and 155 <= my <= 465: use_bag_slot((my - 155) // 26)
                continue
            tx, ty = cx + mx//T, cy + my//T
            if not (0 <= tx < W and 0 <= ty < H) or (tx, ty) not in exp: continue
            if arm: cast(arm, (tx, ty)); continue
            if e.button == 1 and (pygame.key.get_mods() & pygame.KMOD_SHIFT) and g[ty][tx] == ".":
                ally["mode"], ally["scout_target"] = "SCOUT", (tx, ty); ally["callout"] = f"Piper: 'Scouting ({tx}, {ty})!'"; SFX["talk"].play(); continue
            if (tx, ty) == shop and e.button == 1 and max(abs(pl[0]-shop[0]), abs(pl[1]-shop[1])) <= 2:
                shop_open, inv_open, book, talk = True, False, False, False; SFX["talk"].play(); continue
            if (tx, ty) == ally["pos"] and e.button == 1: talk, shop_open, book, inv_open = True, False, False, False; SFX["talk"].play(); msg = f"Piper ({ally['mode']}): 'Need a hand or a salve?'"; continue
            foe = next((f for f in ens if f["pos"] == (tx, ty) and (tx, ty) in vis), None)
            if e.button == 3 and foe and wand > 0:
                wand -= 1; foe["hp"] -= wdmg; fx = (pl, foe["pos"], 12, (120, 220, 255)); SFX["zap"].play()
                if foe["hp"] <= 0: gain_xp(foe); ens.remove(foe)
                resolve_ai()
            elif e.button == 1:
                if foe:
                    if max(abs(pl[0]-tx), abs(pl[1]-ty)) == 1: melee_hit(foe)
                    else: path = astar(pl, (tx, ty), g, {f["pos"] for f in ens if f != foe})[:-1]
                else:
                    blk = {f["pos"] for f in ens if f["pos"] in vis} | (locks if keys == 0 else set()) | {shop}
                    path = astar(pl, (tx, ty), g, blk)
                tmr = spd

    if path and tmr >= spd and hp > 0:
        tmr, pl = 0, path.pop(0); vis = update_fov(pl, exp, rad); wcd += 1; SFX["step"].play()
        if wcd >= (2 if (eq["art"] and eq["art"][3] == "arcane") else 4):
            wcd = 0; wand = min(mwand, wand+1); mp = min(mmp, mp+1)
        if pl in locks and keys > 0: locks.remove(pl); keys -= 1; SFX["pick"].play(); ally["callout"] = "Unlocked door with Golden Key!"

        # Check Hidden Trap Trigger!
        if pl in traps:
            tk = traps.pop(pl)["kind"]; path.clear(); SFX["trap"].play()
            if tk == "spike": hp = max(0, hp - 3); ally["callout"] = "TRAP! Stepped on hidden spikes (-3 HP)!"
            elif tk == "fire": hp = max(0, hp - 5); ally["callout"] = "TRAP! Triggered a fire glyph (-5 HP)!"
            elif tk == "warp":
                floors = [(x, y) for y in range(1, H-1) for x in range(1, W-1) if g[y][x] == "." and (x, y) not in locks]
                pl = random.choice(floors); vis = update_fov(pl, exp, rad); ally["callout"] = "TRAP! Warped across the dungeon!"

        for it in [i for i in its if i["pos"] == pl]:
            its.remove(it)
            if it["t"] == "gold": gold += it["amt"]; SFX["coin"].play(); ally["callout"] = f"Picked up {it['amt']} Gold!"
            elif it["t"] == "key": keys += 1; SFX["pick"].play()
            elif it["t"] == "chest":
                SFX["pick"].play(); gold += 10
                g_loot = random.choice(GEAR_POOL + [("pot", "Health Potion", 8, "heal", "Restores +8 HP")])
                if len(bag) < 12: bag.append(g_loot); ally["callout"] = f"Chest: +10g & {g_loot[1]}!"
                else: ally["callout"] = "Chest: +10g (Backpack full!)"
            elif len(bag) < 12:
                bag.append(it["gear"]); SFX["pick"].play(); ally["callout"] = f"Picked up {it['gear'][1]}!"
        resolve_ai()
        if any(f["pos"] in vis and max(abs(pl[0]-f["pos"][0]), abs(pl[1]-f["pos"][1])) <= 3 for f in ens): path.clear()
    cx, cy = get_cam(); scr.fill((10, 11, 15))
    wl, wd, fl, fd = THEMES[min(2, (dep-1)//4)]
    for vy in range(VH):
        y = cy + vy
        for vx in range(VW):
            x = cx + vx
            if (x, y) in exp:
                l = (x, y) in vis
                pygame.draw.rect(scr, (wl if l else wd) if g[y][x] == "#" else (fl if l else fd), (OX+vx*T, OY+vy*T, T-1, T-1))
    if st in exp and cx <= st[0] < cx+VW and cy <= st[1] < cy+VH: scr.blit(SP["stairs"], (OX+(st[0]-cx)*T, OY+(st[1]-cy)*T))
    for tpos, tdata in traps.items():
        if tdata["revealed"] and tpos in exp and cx <= tpos[0] < cx+VW and cy <= tpos[1] < cy+VH:
            scr.blit(SP["trap"], (OX+(tpos[0]-cx)*T, OY+(tpos[1]-cy)*T))
    for it in its:
        ix, iy = it["pos"]
        if (ix, iy) in exp and cx <= ix < cx+VW and cy <= iy < cy+VH: scr.blit(SP[it["t"]], (OX+(ix-cx)*T, OY+(iy-cy)*T))
    for lx, ly in locks:
        if (lx, ly) in exp and cx <= lx < cx+VW and cy <= ly < cy+VH: scr.blit(SP["door"], (OX+(lx-cx)*T, OY+(ly-cy)*T))
    for px, py in path:
        if cx <= px < cx+VW and cy <= py < cy+VH: pygame.draw.circle(scr, (220, 190, 80), (OX+(px-cx)*T+T//2, OY+(py-cy)*T+T//2), 4)
    if ally["scout_target"]:
        sx, sy = ally["scout_target"]
        if cx <= sx < cx+VW and cy <= sy < cy+VH: pygame.draw.circle(scr, (60, 235, 210), (OX+(sx-cx)*T+T//2, OY+(sy-cy)*T+T//2), 8, 2)
    for f in ens:
        ex, ey = f["pos"]
        if (ex, ey) in vis and cx <= ex < cx+VW and cy <= ey < cy+VH:
            fx_x, fx_y = OX+(ex-cx)*T, OY+(ey-cy)*T; scr.blit(SP[f["role"]], (fx_x, fx_y))
            if f["frozen"] > 0: pygame.draw.rect(scr, (110, 220, 255), (fx_x+2, fx_y+2, T-4, T-4), 2)
            pygame.draw.rect(scr, (200, 80, 255) if f["role"] == "boss" else (80, 220, 80), (fx_x+3, fx_y, int((T-6)*(f["hp"]/f["max"])), 4 if f["role"] == "boss" else 3))
            if f["alert"] > 0: f["alert"] -= 1; scr.blit(fnt.render("!", True, (255, 230, 60)), (fx_x+12, fx_y-16))
            elif f["state"] == "FLEE": scr.blit(fnt.render("?", True, (110, 200, 255)), (fx_x+12, fx_y-16))
    if shop in exp and cx <= shop[0] < cx+VW and cy <= shop[1] < cy+VH: scr.blit(SP["shop"], (OX+(shop[0]-cx)*T, OY+(shop[1]-cy)*T))
    ax, ay = ally["pos"]
    if cx <= ax < cx+VW and cy <= ay < cy+VH: scr.blit(SP["ally"], (OX+(ax-cx)*T, OY+(ay-cy)*T))
    scr.blit(HSPR[ci], (OX+(pl[0]-cx)*T, OY+(pl[1]-cy)*T))
    if fx and fx[2] > 0:
        p1, p2, rem, col = fx
        if p1 == p2: pygame.draw.circle(scr, col, (OX+(p1[0]-cx)*T+T//2, OY+(p1[1]-cy)*T+T//2), (16-rem)*6, 3)
        else: pygame.draw.line(scr, col, (OX+(p1[0]-cx)*T+T//2, OY+(p1[1]-cy)*T+T//2), (OX+(p2[0]-cx)*T+T//2, OY+(p2[1]-cy)*T+T//2), 4)
        fx = (p1, p2, rem-1, col)

    mm_x, mm_y = OX + GW - W*2 - 10, OY + 10
    pygame.draw.rect(scr, (15, 17, 22), (mm_x - 2, mm_y - 2, W*2 + 4, H*2 + 4))
    pygame.draw.rect(scr, (70, 75, 90), (mm_x - 2, mm_y - 2, W*2 + 4, H*2 + 4), 1)
    for ex, ey in exp: pygame.draw.rect(scr, (55, 60, 70) if g[ey][ex] == "#" else (120, 115, 105), (mm_x + ex*2, mm_y + ey*2, 2, 2))
    if shop in exp: pygame.draw.rect(scr, (80, 220, 110), (mm_x + shop[0]*2, mm_y + shop[1]*2, 3, 3))
    if st in exp: pygame.draw.rect(scr, (250, 210, 60), (mm_x + st[0]*2, mm_y + st[1]*2, 3, 3))
    pygame.draw.rect(scr, (50, 230, 210), (mm_x + ax*2, mm_y + ay*2, 3, 3)); pygame.draw.rect(scr, (80, 180, 255), (mm_x + pl[0]*2, mm_y + pl[1]*2, 3, 3))

    if ally["callout"] and not talk and not book and not inv_open and not shop_open: scr.blit(fnt.render(ally["callout"], True, (110, 245, 225)), (OX + 14, OY + 12))

    if shop_open:
        pygame.draw.rect(scr, (38, 32, 18), (OX+80, OY+24, 620, 115), border_radius=8)
        pygame.draw.rect(scr, (245, 200, 50), (OX+80, OY+24, 620, 115), 2, border_radius=8)
        scr.blit(fnt.render(f"DUNGEON SHOPKEEPER  (Your Gold: {gold}g)  �  Press 1-4 to Buy | [S] Close", True, (255, 220, 80)), (OX+98, OY+38))
        scr.blit(fnt.render("[1] Health Potion (12g)      [2] Golden Key (15g)", True, (240, 240, 240)), (OX+98, OY+68))
        scr.blit(fnt.render("[3] Full Mana Refill (10g)   [4] Mystery Rare Gear (25g)", True, (180, 230, 255)), (OX+98, OY+96))
    elif inv_open:
        pygame.draw.rect(scr, (22, 24, 34), (OX+70, OY+24, 690, 465), border_radius=8)
        pygame.draw.rect(scr, (220, 185, 70), (OX+70, OY+24, 690, 465), 2, border_radius=8)
        scr.blit(fnt.render(f"EQUIPPED GEAR  (ATK:{atk} | DEF:{dfn} | MaxHP:{mhp} | Gold:{gold}g)", True, (250, 215, 80)), (OX+90, OY+38))
        scr.blit(fnt.render(f"Weapon:   {eq['wep'][1]}  ({eq['wep'][4]})", True, (240, 240, 245)), (OX+90, OY+64))
        scr.blit(fnt.render(f"Armor:     {eq['arm'][1]}  ({eq['arm'][4]})", True, (240, 240, 245)), (OX+90, OY+86))
        art_txt = f"{eq['art'][1]}  ({eq['art'][4]})" if eq["art"] else "None"
        scr.blit(fnt.render(f"Artifact:  {art_txt}", True, (215, 160, 255)), (OX+90, OY+108))
        scr.blit(fnt.render(f"BACKPACK ({len(bag)}/12) � Click item or press 1-9 to Equip/Use | [I] Close", True, (140, 210, 240)), (OX+90, OY+134))
        for idx, it in enumerate(bag):
            row_y = OY + 156 + idx * 26
            pygame.draw.rect(scr, (34, 37, 50), (OX+88, row_y-2, 650, 23), border_radius=4)
            col = (100, 230, 140) if it[0]=="pot" else ((250, 210, 90) if it[0]=="wep" else ((150, 195, 250) if it[0]=="arm" else (215, 150, 255)))
            scr.blit(fnt.render(f"[{idx+1}] {it[1]}  �  {it[4]}", True, col), (OX+96, row_y+1))
    elif book or arm:
        pygame.draw.rect(scr, (30, 26, 52), (OX+100, OY+14, 480, 72), border_radius=6)
        pygame.draw.rect(scr, (150, 110, 240), (OX+100, OY+14, 480, 72), 2, border_radius=6)
        scr.blit(fnt.render(f"Click target tile for Spell #{arm}..." if arm else "SPELLS: [1] Fireball(4MP) [2] Frost(3MP) [3] Blink(2MP)", True, (240, 230, 255)), (OX+114, OY+26))
        scr.blit(fnt.render("Press B to close Spell Book", True, (170, 160, 200)), (OX+114, OY+54))
    elif talk:
        pygame.draw.rect(scr, (22, 42, 46), (OX+60, OY+14, 540, 80), border_radius=6)
        pygame.draw.rect(scr, (60, 215, 195), (OX+60, OY+14, 540, 80), 2, border_radius=6)
        scr.blit(fnt.render(msg, True, (180, 255, 245)), (OX+74, OY+26))
        scr.blit(fnt.render("[1] Hunt  [2] Guard  [3] Advice/Heal  [4] Scout Ahead  [T] Close", True, (235, 245, 245)), (OX+74, OY+56))

    hy = OY + VH*T
    pygame.draw.rect(scr, (26, 28, 36), (OX, hy, GW, HUD))
    pygame.draw.rect(scr, (210, 55, 55), (OX+8, hy+10, int(110*(hp/mhp)), 18))
    pygame.draw.rect(scr, (70, 140, 240), (OX+8, hy+31, int(110*(mp/mmp)), 10))
    pygame.draw.rect(scr, (90, 220, 150), (OX+8, hy+44, int(110*(xp/(lvl*10))), 4))
    scr.blit(fnt.render(f"{CLASSES[ci][0]} L{lvl} HP:{hp}/{mhp} A:{atk} D:{dfn}", True, (255, 255, 255)), (OX+12, hy+12))
    pygame.draw.rect(scr, (140, 110, 45), (OX+275, hy+11, 80, 28))
    scr.blit(fnt.render(f"[I]Bag:{len(bag)}", True, (255, 245, 210)), (OX+282, hy+17))
    pygame.draw.rect(scr, (75, 55, 125), (OX+363, hy+11, 85, 28))
    scr.blit(fnt.render("[B]Spells", True, (240, 225, 255)), (OX+370, hy+17))
    pygame.draw.rect(scr, (40, 105, 100), (OX+456, hy+11, 76, 28))
    scr.blit(fnt.render("[T]Talk", True, (220, 255, 250)), (OX+464, hy+17))
    scr.blit(fnt.render(f"F:{dep} G:{gold}g K:{keys}", True, (250, 220, 80)), (OX+538, hy+17))
    if pl == st and st not in locks and hp > 0:
        pygame.draw.rect(scr, (200, 165, 45), (OX+680, hy+11, 75, 28))
        scr.blit(fnt.render("[>]Down", True, (20, 20, 20)), (OX+686, hy+17))
    else:
        scr.blit(fnt.render("DEAD(R)" if hp <= 0 else "F:Search P:Sum", True, (255, 100, 100) if hp <= 0 else (175, 180, 190)), (OX+682, hy+17))
    pygame.display.flip()
