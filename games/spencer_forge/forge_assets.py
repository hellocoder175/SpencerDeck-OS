import pygame

PALETTE = [
    (0, 0, 0, 0),         # 0: Transparent
    (20, 22, 28, 255),    # 1: Outline Black
    (245, 248, 255, 255), # 2: Pure White
    (235, 55, 75, 255),   # 3: Crimson Red
    (255, 145, 40, 255),  # 4: Flame Orange
    (250, 210, 55, 255),  # 5: Star Gold
    (65, 215, 115, 255),  # 6: Emerald Green
    (0, 210, 240, 255),   # 7: Spencer Cyan
    (55, 115, 230, 255),  # 8: Cobalt Blue
    (165, 85, 235, 255),  # 9: Royal Purple
    (140, 88, 52, 255),   # 10: Wood / Earth
    (115, 125, 145, 255)  # 11: Steel Gray
]

BEHAVIORS = [
    {"id": "solid", "label": "Solid Wall"},
    {"id": "enemy", "label": "Patrol Enemy"},
    {"id": "weapon", "label": "Plasma Blaster"},
    {"id": "sword", "label": "Energy Sword"},
    {"id": "bounce", "label": "Super Bounce Pad"},
    {"id": "key", "label": "Unlock Key"},
    {"id": "door", "label": "Locked Door"},
    {"id": "coin", "label": "Coin (+100)"},
    {"id": "hazard", "label": "Instant Hazard"},
    {"id": "player", "label": "Hero Spawn"},
    {"id": "goal", "label": "Exit Portal"},
]

def auto_polish_grid(grid):
    h, w = len(grid), len(grid[0])
    out = [row[:] for row in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] == 0:
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and grid[ny][nx] not in (0, 1):
                        out[y][x] = 1
                        break
    return out

def make_preset_sprite(kind):
    g = [[0 for _ in range(16)] for _ in range(16)]
    if kind == "player":
        for y in range(2, 15):
            for x in range(4, 12): g[y][x] = 8
        for x in range(5, 11): g[4][x] = g[5][x] = 7
    elif kind == "solid":
        for y in range(16):
            for x in range(16):
                g[y][x] = 6 if y < 3 else (1 if x in (0, 15) or y in (0, 15) else 11)
        return g
    elif kind == "enemy":
        for y in range(4, 15):
            for x in range(3, 13): g[y][x] = 3
        g[7][5] = g[7][10] = 5
    elif kind in ("weapon", "sword"):
        c_blade = 7 if kind == "weapon" else 4
        for i in range(3, 13):
            g[15 - i][i] = c_blade
            g[14 - i][i] = 2
        g[11][4] = g[12][5] = 5
    elif kind == "bounce":
        for x in range(2, 14):
            g[11][x] = 4; g[12][x] = 5; g[13][x] = 11
    elif kind == "key":
        for y in range(3, 7):
            for x in range(6, 10): g[y][x] = 5
        for y in range(7, 14): g[y][8] = 5
        g[11][9] = g[13][9] = 5
    elif kind == "door":
        for y in range(1, 15):
            for x in range(3, 13): g[y][x] = 10
        g[8][10] = 5
    elif kind == "hazard":
        for x in range(2, 14):
            h = 6 - abs((x % 4) - 2) * 2
            for y in range(15 - h, 15): g[y][x] = 3
    elif kind == "goal":
        for y in range(2, 14):
            for x in range(3, 13): g[y][x] = 7 if (x in (3, 12) or y in (2, 13)) else 9
        return g
    else:
        for y in range(4, 12):
            for x in range(5, 11): g[y][x] = 5
        g[6][7] = 2
    return auto_polish_grid(g)
def make_default_entities():
    """Creates the starter library of customizable Things."""
    presets = [
        ("wall", "Stone Wall", "solid"),
        ("player", "Hero", "player"),
        ("enemy", "Slime Bot", "enemy"),
        ("blaster", "Plasma Gun", "weapon"),
        ("sword", "Fire Sword", "sword"),
        ("spring", "Bounce Pad", "bounce"),
        ("key", "Gold Key", "key"),
        ("door", "Locked Door", "door"),
        ("coin", "Star Coin", "coin"),
        ("goal", "Exit Gate", "goal"),
    ]
    return {
        eid: {"id": eid, "name": name, "behavior": beh, "sprite": make_preset_sprite(beh)}
        for eid, name, beh in presets
    }

def render_sprite(grid, size=48):
    surf = pygame.Surface((16, 16), pygame.SRCALPHA)
    for y in range(16):
        for x in range(16):
            col = PALETTE[grid[y][x] % len(PALETTE)]
            if col[3] > 0:
                surf.set_at((x, y), col)
    return pygame.transform.scale(surf, (size, size))

SKETCH_PENS = [
    {"id": "wall", "name": "Wall / Floor", "color": (245, 248, 255)},
    {"id": "enemy", "name": "Enemy", "color": (235, 55, 75)},
    {"id": "blaster", "name": "Plasma Gun", "color": (0, 210, 240)},
    {"id": "sword", "name": "Fire Sword", "color": (255, 145, 40)},
    {"id": "spring", "name": "Bounce Pad", "color": (250, 210, 55)},
    {"id": "player", "name": "Hero Spawn", "color": (65, 215, 115)},
    {"id": "goal", "name": "Exit Gate", "color": (165, 85, 235)},
]

def compile_sketch_to_grid(sketch_strokes, cols=24, rows=14, canvas_rect=None):
    grid = [["empty" for _ in range(cols)] for _ in range(rows)]
    if not canvas_rect or not sketch_strokes:
        return grid, "Draw platforms, weapons, or enemies first!"

    has_player = has_goal = False
    placed = 0
    for stroke in sketch_strokes:
        kind = stroke["kind"]
        for px, py in stroke["points"]:
            nx = (px - canvas_rect.x) / max(1, canvas_rect.w)
            ny = (py - canvas_rect.y) / max(1, canvas_rect.h)
            gx = max(0, min(cols - 1, int(nx * cols)))
            gy = max(0, min(rows - 1, int(ny * rows)))
            if kind == "player":
                if not has_player:
                    grid[gy][gx] = "player"; has_player = True; placed += 1
            elif kind == "goal":
                if not has_goal:
                    grid[gy][gx] = "goal"; has_goal = True; placed += 1
            elif grid[gy][gx] == "empty":
                grid[gy][gx] = kind; placed += 1

    if not has_player:
        grid[rows - 3][2] = "player"; grid[rows - 2][2] = "wall"
    if not has_goal:
        grid[rows - 3][cols - 3] = "goal"; grid[rows - 2][cols - 3] = "wall"
    return grid, f"Bob turned your sketch into {placed} interactive tiles!"
