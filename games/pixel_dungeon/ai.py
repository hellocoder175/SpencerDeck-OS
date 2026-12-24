import random
from settings import GRID_W, GRID_H
from world import astar, update_fov

def find_frontier(ax, ay, grid, explored):
    best_t, best_d = None, 9999
    for ex, ey in explored:
        if grid[ey][ex] != ".":
            continue
        if any(0 <= ex+dx < GRID_W and 0 <= ey+dy < GRID_H and (ex+dx, ey+dy) not in explored for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]):
            d = abs(ex - ax) + abs(ey - ay)
            if d < best_d:
                best_d, best_t = d, (ex, ey)
    return best_t

def run_ai_turns(player, hp, mhp, grid, enemies, ally, visible, explored, items, stairs, traps, secrets, sfx, on_kill):
    if ally["hp"] > 0:
        ax, ay = ally["pos"]
        if ally["mode"] == "FOLLOW" and hp <= mhp * 0.4 and ally["heals"] > 0 and max(abs(ax - player[0]), abs(ay - player[1])) <= 2:
            ally["heals"] -= 1; hp = min(mhp, hp + 6)
            ally["callout"] = "Piper: 'Hang in there! Used a healing salve (+6 HP)!'"
            sfx["pick"].play()

        scan_r = 10 if ally["mode"] in ("HUNT", "SCOUT") else 4
        near_foes = [f for f in enemies if max(abs(f["pos"][0] - ax), abs(f["pos"][1] - ay)) <= scan_r]
        target_foe = min(near_foes, key=lambda f: max(abs(f["pos"][0] - ax), abs(f["pos"][1] - ay))) if near_foes else None

        steps = 2 if ally["mode"] in ("HUNT", "SCOUT") else 1
        for _ in range(steps):
            ax, ay = ally["pos"]
            if target_foe and target_foe in enemies:
                fx, fy = target_foe["pos"]
                if max(abs(ax - fx), abs(ay - fy)) == 1:
                    target_foe["hp"] -= 5; sfx["hit"].play()
                    if target_foe["hp"] <= 0:
                        on_kill(target_foe); enemies.remove(target_foe)
                    break
                else:
                    blockers = ({e["pos"] for e in enemies} - {(fx, fy)}) | {player}
                    st = astar((ax, ay), (fx, fy), grid, blockers)
                    if st and st[0] not in blockers and st[0] != (fx, fy): ally["pos"] = st[0]
                    else: break
            elif ally["mode"] == "SCOUT":
                goal = ally["scout_target"] or find_frontier(ax, ay, grid, explored)
                if not goal or (ax, ay) == goal:
                    ally["scout_target"] = None; goal = find_frontier(ax, ay, grid, explored)
                if goal:
                    blockers = {e["pos"] for e in enemies} | {player}
                    st = astar((ax, ay), goal, grid, blockers)
                    if st and st[0] not in blockers: ally["pos"] = st[0]
                    else: ally["scout_target"] = None; break
                else:
                    ally["mode"] = "FOLLOW"; ally["callout"] = "Piper: 'Whole floor mapped! Returning to you.'"; break
            elif max(abs(ax - player[0]), abs(ay - player[1])) > 1:
                st = astar((ax, ay), player, grid, {e["pos"] for e in enemies})
                if len(st) > 1: ally["pos"] = st[0]
                else: break

        ally_vis = update_fov(ally["pos"], explored, 4)
        visible |= ally_vis
        # Piper automatically spots traps and secret doors near him!
        for tpos, tdata in traps.items():
            if not tdata["revealed"] and max(abs(tpos[0]-ally["pos"][0]), abs(tpos[1]-ally["pos"][1])) <= 2:
                tdata["revealed"] = True; ally["callout"] = "Piper: 'Watch out�spotted a hidden trap!'"; sfx["alert"].play()
        for spos in list(secrets):
            if max(abs(spos[0]-ally["pos"][0]), abs(spos[1]-ally["pos"][1])) <= 2:
                secrets.remove(spos); grid[spos[1]][spos[0]] = "."; ally["callout"] = "Piper: 'Found a secret room wall!'"; sfx["alert"].play()
        if stairs in ally_vis and not ally.get("found_stairs"):
            ally["found_stairs"] = True; ally["callout"] = "Piper: 'Found the exit stairs on the radar!'"; sfx["alert"].play()

    occupied = {e["pos"] for e in enemies}
    for e in enemies:
        if e["frozen"] > 0: e["frozen"] -= 1; continue
        ex, ey = e["pos"]; dist = max(abs(player[0] - ex), abs(player[1] - ey)); sees = (ex, ey) in visible and dist <= 5
        if sees:
            if e["state"] == "PATROL": e["alert"] = 18; sfx["alert"].play()
            e["mem"] = player
            for other in enemies:
                if other["state"] == "PATROL" and max(abs(other["pos"][0] - ex), abs(other["pos"][1] - ey)) <= 4:
                    other["state"], other["mem"], other["alert"] = "HUNT", player, 18
        if e["role"] != "boss" and e["hp"] <= e["max"] * 0.3 and e["mem"]: e["state"] = "FLEE"
        elif sees or e["mem"]: e["state"] = "HUNT"
        else: e["state"] = "PATROL"

        if e["state"] == "FLEE":
            opts = [(ex+dx, ey+dy) for dx in (-1,0,1) for dy in (-1,0,1) if (dx or dy) and 0 <= ex+dx < GRID_W and 0 <= ey+dy < GRID_H and grid[ey+dy][ex+dx] == "." and (ex+dx, ey+dy) not in occupied | {player, ally["pos"]}]
            if opts:
                best_t = max(opts, key=lambda t: max(abs(t[0] - player[0]), abs(t[1] - player[1])))
                occupied.remove((ex, ey)); e["pos"] = best_t; occupied.add(best_t)
        elif e["state"] == "HUNT":
            if dist == 1: hp -= (2 if e["role"] == "boss" else 1); sfx["hit"].play()
            else:
                goal = e["mem"]
                if e["role"] == "flank" and dist > 2:
                    fx, fy = player[0] + (1 if player[0] > ex else -1), player[1] + (1 if player[1] > ey else -1)
                    if 0 <= fx < GRID_W and 0 <= fy < GRID_H and grid[fy][fx] == ".": goal = (fx, fy)
                step = astar((ex, ey), goal, grid, (occupied - {(ex, ey)}) | {ally["pos"]})
                if step and step[0] not in (player, ally["pos"]): occupied.remove((ex, ey)); e["pos"] = step[0]; occupied.add(step[0])
                elif (ex, ey) == e["mem"]: e["mem"] = None
        elif random.random() < 0.35:
            opts = [(ex+dx, ey+dy) for dx in (-1,0,1) for dy in (-1,0,1) if (dx or dy) and 0 <= ex+dx < GRID_W and 0 <= ey+dy < GRID_H and grid[ey+dy][ex+dx] == "." and (ex+dx, ey+dy) not in occupied | {player, ally["pos"]}]
            if opts: nxt = random.choice(opts); occupied.remove((ex, ey)); e["pos"] = nxt; occupied.add(nxt)
    return max(0, hp)

def talk_reply(choice, ally, depth, hp, mhp, has_key):
    if choice == 1: ally["mode"], ally["scout_target"] = "HUNT", None; return "Piper: 'Charging ahead! Hunting down nearby monsters!'"
    elif choice == 2: ally["mode"], ally["scout_target"] = "FOLLOW", None; return "Piper: 'Staying right by your side�and ready with healing salves!'"
    elif choice == 4: ally["mode"], ally["scout_target"] = "SCOUT", None; return "Piper: 'Scouting ahead! I'll watch for traps and secret walls!'"
    else:
        if hp < mhp and ally["heals"] > 0: ally["heals"] -= 1; return "HEAL"
        if not has_key: return f"Piper: 'We still need a Golden Key for Floor {depth}!'"
        return "Piper: 'Press F near suspicious walls to search for secret rooms & traps!'"
