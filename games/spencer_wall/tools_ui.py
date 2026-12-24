import os
import math
import pygame

PALETTE = [
    (18, 20, 28), (245, 247, 250), (235, 65, 75), (255, 145, 35),
    (255, 220, 50), (65, 205, 105), (45, 195, 225), (55, 105, 235),
    (155, 75, 235), (245, 95, 175), (140, 90, 55), (125, 135, 150),
]

TOOLS = ["BRUSH", "GLOW", "LINE", "RECT", "CIRCLE", "STAR", "FILL", "CLEAR", "UNDO", "APPLY"]

def draw_star(surf, col, cx, cy, r):
    pts = []
    for i in range(10):
        ang = i * math.pi / 5 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.44
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    pygame.draw.polygon(surf, col, pts)

def flood_fill(surf, x, y, new_col):
    w, h = surf.get_size()
    if not (0 <= x < w and 0 <= y < h):
        return
    target = surf.get_at((x, y))[:3]
    if target == new_col:
        return
    stack = [(x, y)]
    visited = set()
    while stack:
        cx, cy = stack.pop()
        if (cx, cy) in visited or not (0 <= cx < w and 0 <= cy < h):
            continue
        if surf.get_at((cx, cy))[:3] != target:
            continue
        visited.add((cx, cy))
        surf.set_at((cx, cy), new_col)
        if len(visited) > 180000:
            break
        stack.extend([(cx + 2, cy), (cx - 2, cy), (cx, cy + 2), (cx, cy - 2)])
        pygame.draw.rect(surf, new_col, (cx - 1, cy - 1, 3, 3))

def draw_toolbar(surf, font, W, top_h, active_tool, active_col, brush_sz):
    pygame.draw.rect(surf, (26, 28, 36), (0, 0, W, top_h))
    pygame.draw.line(surf, (70, 75, 90), (0, top_h), (W, top_h), 2)
    btn_rects = []
    bw = max(62, (W - 24) // len(TOOLS) - 6)
    bh = int(top_h * 0.44)
    for i, name in enumerate(TOOLS):
        r = pygame.Rect(12 + i * (bw + 6), 8, bw, bh)
        btn_rects.append((name, r))
        is_apply = (name == "APPLY")
        sel = (name == active_tool)
        bg = (45, 185, 95) if is_apply else ((65, 135, 245) if sel else (45, 48, 60))
        pygame.draw.rect(surf, bg, r, border_radius=6)
        lbl = font.render(name, True, (255, 255, 255))
        surf.blit(lbl, (r.centerx - lbl.get_width() // 2, r.centery - lbl.get_height() // 2))

    col_rects = []
    cy = bh + 16
    cw = max(28, min(46, (W - 220) // len(PALETTE) - 6))
    ch = top_h - cy - 8
    for i, c in enumerate(PALETTE):
        r = pygame.Rect(12 + i * (cw + 6), cy, cw, ch)
        col_rects.append((c, r))
        pygame.draw.rect(surf, c, r, border_radius=5)
        if c == active_col:
            pygame.draw.rect(surf, (255, 255, 255), r.inflate(4, 4), 3, border_radius=6)

    sz_lbl = font.render(f"Size:{brush_sz} [+/-]  [ESC]:Home", True, (210, 215, 225))
    surf.blit(sz_lbl, (W - sz_lbl.get_width() - 14, cy + ch // 2 - sz_lbl.get_height() // 2))
    return btn_rects, col_rects

def ensure_cover(folder):
    path = os.path.join(folder, "cover.png")
    if os.path.exists(path):
        return
    s = pygame.Surface((256, 256))
    s.fill((35, 45, 75))
    for i, c in enumerate([(235, 65, 75), (255, 200, 50), (65, 205, 105), (45, 195, 225)]):
        pygame.draw.circle(s, c, (65 + i * 42, 110 + (i % 2) * 30), 34)
    draw_star(s, (255, 255, 255), 128, 128, 36)
    pygame.image.save(s, path)
