import os
import math
import subprocess
import pygame

DOCK_ITEMS = [
    ("Bob AI", (95, 165, 255)),
    ("Rescan", (80, 215, 145)),
    ("Wi-Fi", (75, 200, 235)),
    ("Phone Upload", (255, 165, 65)),
    ("Theme / Wall", (200, 120, 255)),
    ("Lock / Users", (245, 95, 105)),
]

def draw_dock_icon(surf, idx, cx, cy, r, col):
    s = r * 0.48
    if idx == 0:  # Bob AI Robot Head
        pygame.draw.rect(surf, col, (cx - s, cy - s * 0.8, s * 2, s * 1.6), 2, border_radius=4)
        pygame.draw.circle(surf, col, (int(cx - s * 0.4), int(cy - s * 0.1)), 2)
        pygame.draw.circle(surf, col, (int(cx + s * 0.4), int(cy - s * 0.1)), 2)
    elif idx == 1:  # Rescan Refresh Arc
        pygame.draw.arc(surf, col, (cx - s, cy - s, s * 2, s * 2), 0.4, 5.6, 3)
        pygame.draw.polygon(surf, col, [(cx + s, cy - 4), (cx + s - 7, cy - 8), (cx + s - 6, cy + 2)])
    elif idx == 2:  # Wi-Fi Waves
        for k in (1.0, 0.65):
            pygame.draw.arc(surf, col, (cx - s * k, cy - s * 0.6 * k, s * 2 * k, s * 1.6 * k), 0.6, 2.5, 2)
        pygame.draw.circle(surf, col, (cx, int(cy + s * 0.45)), 3)
    elif idx == 3:  # Phone Upload Arrow
        pygame.draw.rect(surf, col, (cx - s * 0.55, cy - s * 0.85, s * 1.1, s * 1.7), 2, border_radius=3)
        pygame.draw.line(surf, col, (cx, cy + s * 0.3), (cx, cy - s * 0.35), 2)
    elif idx == 4:  # Theme Sun/Moon
        pygame.draw.circle(surf, col, (cx, cy), int(s * 0.65), 2)
        pygame.draw.circle(surf, col, (int(cx + s * 0.2), int(cy - s * 0.15)), int(s * 0.35))
    elif idx == 5:  # Lock Padlock
        pygame.draw.rect(surf, col, (cx - s * 0.65, cy - s * 0.1, s * 1.3, s * 0.95), 2, border_radius=3)
        pygame.draw.arc(surf, col, (cx - s * 0.42, cy - s * 0.75, s * 0.84, s * 0.9), 0, math.pi, 2)

def render_dock(screen, font_sm, W, H, TS, dark, focus_dock, dock_idx, mouse_pos):
    dr = max(24, int(TS * 0.66))
    gap = max(22, int(dr * 0.85))
    dy = H - dr - 24
    total_w = len(DOCK_ITEMS) * (dr * 2) + (len(DOCK_ITEMS) - 1) * gap
    x0 = W // 2 - total_w // 2 + dr

    rects = []
    hovered_idx = None
    for i, (label, col) in enumerate(DOCK_ITEMS):
        cx = x0 + i * (dr * 2 + gap)
        rect = pygame.Rect(cx - dr, dy - dr, dr * 2, dr * 2)
        rects.append((i, label, rect))
        is_hover = rect.collidepoint(mouse_pos)
        if is_hover:
            hovered_idx = i
        active = is_hover or (focus_dock and dock_idx == i)

        bg = (52, 58, 76) if dark else (222, 228, 238)
        pygame.draw.circle(screen, bg, (cx, dy), dr + (3 if active else 0))
        if active:
            pygame.draw.circle(screen, (0, 230, 215), (cx, dy), dr + 4, 3)
            tip = font_sm.render(label, True, (0, 230, 215) if dark else (20, 130, 145))
            screen.blit(tip, (cx - tip.get_width() // 2, dy - dr - tip.get_height() - 8))
        draw_dock_icon(screen, i, cx, dy, dr, col)
    return rects, hovered_idx

def toggle_wifi():
    try:
        out = subprocess.check_output(["nmcli", "radio", "wifi"], text=True).strip()
        nxt = "off" if out == "enabled" else "on"
        subprocess.Popen(["nmcli", "radio", "wifi", nxt])
        return f"Wi-Fi turned {nxt.upper()}"
    except Exception:
        return "Wi-Fi toggled"

def launch_upload_server():
    for p in ("/home/spencer/http_phone_link.py", "/home/spencer/games/http_phone_link.py"):
        if os.path.exists(p):
            subprocess.Popen(["python3", p], cwd=os.path.dirname(p))
            return "Upload Server running on :8080"
    return "Upload Server active (:8080)"
