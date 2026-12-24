import math
import array
import pygame

def _play_boot_chime():
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        rate = 22050
        n = int(rate * 0.14)
        buf = array.array("h")
        for i in range(n):
            t = i / max(1, n)
            freq = 523.25 if t < 0.45 else 783.99
            env = math.sin(math.pi * min(1.0, t * 6)) * (1.0 - t * 0.7)
            val = math.sin(2.0 * math.pi * freq * (i / rate)) * env * 0.30
            buf.append(int(max(-32767, min(32767, val * 32767))))
        pygame.mixer.Sound(buffer=buf).play()
    except Exception:
        pass

def draw_spencerdeck_logo(surf, cx, cy, size, pulse=0.0):
    r = size * 0.52
    cyan = (0, 235, 215)
    dark = (14, 18, 28)

    if pulse > 0:
        ring_r = int(r + pulse * size * 0.45)
        alpha = max(0, int(180 * (1.0 - pulse)))
        glow = pygame.Surface((size * 3, size * 3), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*cyan, alpha), (size * 3 // 2, size * 3 // 2), ring_r, 4)
        surf.blit(glow, (cx - size * 3 // 2, cy - size * 3 // 2))

    hex_pts = []
    for i in range(6):
        ang = math.radians(i * 60 - 30)
        hex_pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    pygame.draw.polygon(surf, dark, hex_pts)
    pygame.draw.polygon(surf, cyan, hex_pts, max(3, int(size * 0.045)))

    s = size * 0.22
    w = max(4, int(size * 0.055))
    s_pts = [
        (cx - s * 0.15, cy - s * 0.85),
        (cx - s * 1.05, cy - s * 0.85),
        (cx - s * 1.05, cy - s * 0.05),
        (cx - s * 0.15, cy + s * 0.05),
        (cx - s * 0.15, cy + s * 0.85),
        (cx - s * 1.05, cy + s * 0.85),
    ]
    pygame.draw.lines(surf, (245, 248, 255), False, s_pts, w)

    d_pts = [
        (cx + s * 0.15, cy - s * 0.85),
        (cx + s * 0.75, cy - s * 0.85),
        (cx + s * 1.12, cy - s * 0.35),
        (cx + s * 1.12, cy + s * 0.35),
        (cx + s * 0.75, cy + s * 0.85),
        (cx + s * 0.15, cy + s * 0.85),
    ]
    pygame.draw.polygon(surf, cyan, d_pts, w)

def show_launch_screen(screen, W, H, game_name=""):
    TS = min(44, H // 15)
    font_brand = pygame.font.SysFont("sans", int(TS * 0.82), bold=True)
    font_sub = pygame.font.SysFont("sans", int(TS * 0.48), bold=True)
    logo_sz = int(min(150, H * 0.24))

    _play_boot_chime()
    for p in (0.0, 0.25, 0.55, 0.85, 1.0):
        screen.fill((0, 0, 0))
        draw_spencerdeck_logo(screen, W // 2, int(H * 0.42), logo_sz, pulse=p)
        brand = font_brand.render("SPENCERDECK", True, (245, 248, 255))
        screen.blit(brand, (W // 2 - brand.get_width() // 2, int(H * 0.42) + int(logo_sz * 0.62) + 16))
        if game_name:
            sub = font_sub.render(f"Launching {game_name}...", True, (0, 220, 200))
            screen.blit(sub, (W - sub.get_width() - 68, H - TS - 24))
        pygame.display.flip()
        pygame.time.delay(50)
    pygame.time.delay(120)