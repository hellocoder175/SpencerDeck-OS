import heapq, random
from settings import GRID_W, GRID_H, GEAR_POOL

def make_map(depth):
    grid = [["#"] * GRID_W for _ in range(GRID_H)]
    rooms = []
    for _ in range(40):
        rw, rh = random.randint(5, 10), random.randint(5, 10)
        rx, ry = random.randint(2, GRID_W - rw - 3), random.randint(2, GRID_H - rh - 3)
        for y in range(ry, ry + rh):
            for x in range(rx, rx + rw):
                grid[y][x] = "."
        cx, cy = rx + rw // 2, ry + rh // 2
        if rooms:
            px, py = min(rooms, key=lambda r: abs(r[0] - cx) + abs(r[1] - cy))
            for x in range(min(px, cx), max(px, cx) + 1): grid[py][x] = "."
            for y in range(min(py, cy), max(py, cy) + 1): grid[y][cx] = "."
        rooms.append((cx, cy))

    start_room = rooms[0]
    exit_room = max(rooms, key=lambda r: abs(r[0] - start_room[0]) + abs(r[1] - start_room[1]))
    other_rooms = [r for r in rooms if r not in (start_room, exit_room)]

    # Place Shopkeeper in a room near the start
    shop_room = min(other_rooms, key=lambda r: abs(r[0] - start_room[0]) + abs(r[1] - start_room[1]))
    shop_pos = shop_room
    regular_rooms = [r for r in other_rooms if r != shop_room]

    ehp = 12 + (depth - 1) * 2
    enemies = []
    used_pos = {start_room, exit_room, shop_pos}
    for r in regular_rooms:
        for _ in range(random.randint(2, 4)):
            ex, ey = r[0] + random.randint(-2, 2), r[1] + random.randint(-2, 2)
            if 1 <= ex < GRID_W - 1 and 1 <= ey < GRID_H - 1 and grid[ey][ex] == "." and (ex, ey) not in used_pos:
                used_pos.add((ex, ey))
                enemies.append({"pos": (ex, ey), "hp": ehp, "max": ehp, "role": random.choice(["brute", "flank"]), "state": "PATROL", "mem": None, "alert": 0, "frozen": 0})

    if depth % 5 == 0:
        bhp = 32 + depth * 2
        bx, by = exit_room
        bpos = (bx - 1 if grid[by][bx - 1] == "." else bx, by)
        enemies.append({"pos": bpos, "hp": bhp, "max": bhp, "role": "boss", "state": "PATROL", "mem": None, "alert": 0, "frozen": 0})

    items = []
    for i, r in enumerate(regular_rooms):
        ix, iy = r[0] + 1, r[1]
        if grid[iy][ix] == "." and (ix, iy) not in used_pos:
            used_pos.add((ix, iy))
            if i % 3 == 0:
                items.append({"pos": (ix, iy), "t": "chest"})
            elif i % 4 == 0:
                g_item = random.choice(GEAR_POOL)
                items.append({"pos": (ix, iy), "t": g_item[0], "gear": g_item})
            else:
                items.append({"pos": (ix, iy), "t": "pot", "gear": ("pot", "Health Potion", 8, "heal", "Restores +8 HP")})

    # Hidden Traps scattered across floors (invisible until stepped on or Searched with F!)
    traps = {}
    for r in regular_rooms:
        for _ in range(random.randint(1, 2)):
            tx, ty = r[0] + random.randint(-2, 2), r[1] + random.randint(-2, 2)
            if 1 <= tx < GRID_W - 1 and 1 <= ty < GRID_H - 1 and grid[ty][tx] == "." and (tx, ty) not in used_pos:
                used_pos.add((tx, ty))
                traps[(tx, ty)] = {"kind": random.choice(["spike", "fire", "warp"]), "revealed": False}

    # Carve 2 Hidden Secret Rooms behind concealed walls ('S')!
    secret_walls = set()
    for _ in range(18):
        if len(secret_walls) >= 2: break
        sx, sy = random.randint(6, GRID_W - 7), random.randint(6, GRID_H - 7)
        if grid[sy][sx] == "#" and grid[sy][sx - 1] == "." and all(grid[sy + dy][sx + dx] == "#" for dy in (-1, 0, 1) for dx in (1, 2, 3)):
            secret_walls.add((sx, sy))
            for dy in (-1, 0, 1):
                for dx in (1, 2, 3):
                    grid[sy + dy][sx + dx] = "."
            items.append({"pos": (sx + 2, sy), "t": "chest"})
            items.append({"pos": (sx + 2, sy - 1), "t": "gold", "amt": 25})

    locked_tiles = {exit_room}
    for vr in random.sample(regular_rooms, min(4, len(regular_rooms))):
        vx, vy = vr[0], vr[1] - 1
        if grid[vy][vx] == "." and (vx, vy) not in used_pos:
            locked_tiles.add((vx, vy))
            items.append({"pos": (vx, vy), "t": "chest"})

    for kr in random.sample(regular_rooms, min(len(locked_tiles), len(regular_rooms))):
        kx, ky = kr[0] - 1, kr[1]
        if grid[ky][kx] != ".": kx, ky = kr
        items.append({"pos": (kx, ky), "t": "key"})

    sx, sy = start_room
    ally_pos = (sx + 1, sy) if grid[sy][sx + 1] == "." else (sx, sy)
    return grid, start_room, ally_pos, shop_pos, enemies, items, exit_room, locked_tiles, traps, secret_walls, set()

def astar(start, goal, grid, blocked):
    if not (0 <= goal[0] < GRID_W and 0 <= goal[1] < GRID_H) or grid[goal[1]][goal[0]] == "#" or goal in blocked:
        return []
    q, came, gs = [(0, start)], {}, {start: 0}
    steps = 0
    while q and steps < 3500:
        steps += 1
        _, cur = heapq.heappop(q)
        if cur == goal:
            path = []
            while cur in came:
                path.append(cur); cur = came[cur]
            return path[::-1]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = cur[0] + dx, cur[1] + dy
                if (dx or dy) and 0 <= nx < GRID_W and 0 <= ny < GRID_H and grid[ny][nx] != "#" and (nx, ny) not in blocked:
                    if dx and dy and (grid[cur[1]][nx] == "#" or grid[ny][cur[0]] == "#"):
                        continue
                    ng = gs[cur] + (1.4 if dx and dy else 1)
                    if ng < gs.get((nx, ny), 999):
                        came[(nx, ny)], gs[(nx, ny)] = cur, ng
                        heapq.heappush(q, (ng + max(abs(nx - goal[0]), abs(ny - goal[1])), (nx, ny)))
    return []

def update_fov(player, explored, radius):
    vis = {
        (x, y)
        for y in range(max(0, player[1] - radius), min(GRID_H, player[1] + radius + 1))
        for x in range(max(0, player[0] - radius), min(GRID_W, player[0] + radius + 1))
        if (x - player[0]) ** 2 + (y - player[1]) ** 2 <= radius * radius + 2
    }
    explored |= vis
    return vis
