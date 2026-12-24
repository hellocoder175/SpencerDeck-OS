import os
import math
import pygame

def draw_heart(surf, x, y, r, color=(255, 25, 45)):
    pts = [
        (x, y + r),
        (x - r, y - r * 0.1),
        (x - r * 0.5, y - r * 0.75),
        (x, y - r * 0.3),
        (x + r * 0.5, y - r * 0.75),
        (x + r, y - r * 0.1),
    ]
    pygame.draw.polygon(surf, color, pts)

def draw_monster(surf, cx, cy, scale, stage, bob):
    s = scale
    y = cy + math.sin(bob * 4.0) * 6 * s
    if stage == 0:
        # Cheerful Chibi Skeleton in Blue Hoodie
        pygame.draw.rect(surf, (45, 115, 230), (cx - 34 * s, y + 10 * s, 68 * s, 54 * s), border_radius=10)
        pygame.draw.line(surf, (255, 255, 255), (cx, y + 14 * s), (cx, y + 62 * s), max(2, int(3 * s)))
        pygame.draw.circle(surf, (245, 245, 250), (int(cx), int(y - 18 * s)), int(30 * s))
        pygame.draw.rect(surf, (245, 245, 250), (cx - 20 * s, y - 4 * s, 40 * s, 18 * s), border_radius=5)
        pygame.draw.circle(surf, (15, 15, 20), (int(cx - 11 * s), int(y - 20 * s)), int(7 * s))
        pygame.draw.circle(surf, (15, 15, 20), (int(cx + 11 * s), int(y - 20 * s)), int(7 * s))
        pygame.draw.circle(surf, (90, 220, 255), (int(cx - 11 * s), int(y - 20 * s)), int(3 * s))
        pygame.draw.arc(surf, (15, 15, 20), (cx - 16 * s, y - 8 * s, 32 * s, 16 * s), math.pi, 2 * math.pi, 3)
    else:
        # Friendly Security Robot
        pygame.draw.rect(surf, (170, 180, 195), (cx - 38 * s, y - 34 * s, 76 * s, 64 * s), border_radius=8)
        pygame.draw.rect(surf, (20, 35, 50), (cx - 28 * s, y - 22 * s, 56 * s, 26 * s), border_radius=4)
        pygame.draw.circle(surf, (80, 255, 140), (int(cx - 12 * s), int(y - 9 * s)), int(6 * s))
        pygame.draw.circle(surf, (80, 255, 140), (int(cx + 12 * s), int(y - 9 * s)), int(6 * s))
        pygame.draw.line(surf, (255, 210, 50), (cx, y - 34 * s), (cx, y - 54 * s), 4)
        pygame.draw.circle(surf, (255, 65, 65), (int(cx), int(y - 56 * s)), int(7 * s))

def draw_buttons(surf, font, W, H, TS, active_idx, in_menu):
    labels = ["FIGHT", "ACT", "ITEM", "MERCY"]
    bw = min(210, (W - 120) // 4)
    bh = int(TS * 1.25)
    gap = (W - bw * 4) // 5
    y = H - bh - 18
    rects = []
    for i, text in enumerate(labels):
        x = gap + i * (bw + gap)
        rect = pygame.Rect(x, y, bw, bh)
        rects.append(rect)
        sel = in_menu and (i == active_idx)
        col = (255, 235, 50) if sel else (255, 140, 35)
        pygame.draw.rect(surf, col, rect, 3)
        lbl = font.render(text, True, col)
        surf.blit(lbl, (rect.centerx - lbl.get_width() // 2 + 10, rect.centery - lbl.get_height() // 2))
        if sel:
            draw_heart(surf, rect.x + 22, rect.centery, 10)
    return rects

def ensure_cover(folder):
    path = os.path.join(folder, "cover.png")
    if os.path.exists(path):
        return
    surf = pygame.Surface((256, 256))
    surf.fill((12, 12, 16))
    pygame.draw.rect(surf, (255, 255, 255), (28, 28, 200, 200), 6)
    draw_heart(surf, 128, 132, 46, (255, 25, 45))
    pygame.image.save(surf, path)
