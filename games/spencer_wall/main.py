import os
import sys
import math
import pygame
from tools_ui import PALETTE, draw_star, flood_fill, draw_toolbar, ensure_cover

WALL_PATH = os.path.expanduser("~/spencer_wallpaper.png")

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    ensure_cover(".")
    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font = pygame.font.SysFont("sans", int(TS * 0.48), bold=True)
    toast_font = pygame.font.SysFont("sans", int(TS * 0.8), bold=True)

    top_h = max(84, int(H * 0.14))
    canvas_h = H - top_h
    canvas = pygame.Surface((W, canvas_h))
    if os.path.exists(WALL_PATH):
        try:
            loaded = pygame.image.load(WALL_PATH).convert()
            canvas.blit(pygame.transform.smoothscale(loaded, (W, canvas_h)), (0, 0))
        except Exception:
            canvas.fill((28, 32, 44))
    else:
        canvas.fill((28, 32, 44))

    undo_stack = [canvas.copy()]
    tool, color, brush_sz = "BRUSH", (45, 195, 225), 10
    drawing, start_pos, last_pos, toast_timer = False, None, None, 0.0

    def push_undo():
        undo_stack.append(canvas.copy())
        if len(undo_stack) > 10:
            undo_stack.pop(0)

    def apply_shape(surf, p0, p1):
        x0, y0 = p0
        x1, y1 = p1
        if tool == "LINE":
            pygame.draw.line(surf, color, p0, p1, brush_sz)
        elif tool == "RECT":
            r = pygame.Rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            pygame.draw.rect(surf, color, r, max(3, brush_sz // 2))
        elif tool == "CIRCLE":
            rad = max(4, int(math.hypot(x1 - x0, y1 - y0)))
            pygame.draw.circle(surf, color, p0, rad, max(3, brush_sz // 2))
        elif tool == "STAR":
            rad = max(10, int(math.hypot(x1 - x0, y1 - y0)))
            draw_star(surf, color, x0, y0, rad)

    running = True
    while running:
        dt = min(0.05, clock.tick(60) / 1000.0)
        toast_timer = max(0.0, toast_timer - dt)
        btn_rects, col_rects = draw_toolbar(screen, font, W, top_h, tool, color, brush_sz)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_RIGHTBRACKET):
                    brush_sz = min(48, brush_sz + 4)
                elif ev.key in (pygame.K_MINUS, pygame.K_LEFTBRACKET):
                    brush_sz = max(2, brush_sz - 4)
                elif ev.key == pygame.K_z and len(undo_stack) > 1:
                    undo_stack.pop(); canvas.blit(undo_stack[-1], (0, 0))
                elif ev.key == pygame.K_s:
                    pygame.image.save(pygame.transform.smoothscale(canvas, (W, H)), WALL_PATH)
                    toast_timer = 2.2
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                mx, my = ev.pos
                if my < top_h:
                    for name, r in btn_rects:
                        if r.collidepoint(mx, my):
                            if name == "CLEAR":
                                push_undo(); canvas.fill(color)
                            elif name == "UNDO" and len(undo_stack) > 1:
                                undo_stack.pop(); canvas.blit(undo_stack[-1], (0, 0))
                            elif name == "APPLY":
                                pygame.image.save(pygame.transform.smoothscale(canvas, (W, H)), WALL_PATH)
                                toast_timer = 2.2
                            else:
                                tool = name
                    for c, r in col_rects:
                        if r.collidepoint(mx, my):
                            color = c
                else:
                    cy = my - top_h
                    push_undo()
                    if tool == "FILL":
                        flood_fill(canvas, mx, cy, color)
                    else:
                        drawing, start_pos, last_pos = True, (mx, cy), (mx, cy)
            elif ev.type == pygame.MOUSEMOTION and drawing:
                cx, cy = ev.pos[0], ev.pos[1] - top_h
                if tool in ("BRUSH", "GLOW"):
                    if tool == "GLOW":
                        glow_c = tuple(min(255, int(c * 0.5 + 90)) for c in color)
                        pygame.draw.line(canvas, glow_c, last_pos, (cx, cy), brush_sz + 10)
                    pygame.draw.line(canvas, color, last_pos, (cx, cy), brush_sz)
                    pygame.draw.circle(canvas, color, (cx, cy), brush_sz // 2)
                    last_pos = (cx, cy)
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and drawing:
                cx, cy = ev.pos[0], ev.pos[1] - top_h
                if tool in ("LINE", "RECT", "CIRCLE", "STAR"):
                    apply_shape(canvas, start_pos, (cx, cy))
                drawing = False

        screen.blit(canvas, (0, top_h))
        if drawing and tool in ("LINE", "RECT", "CIRCLE", "STAR"):
            mx, my = pygame.mouse.get_pos()
            apply_shape(screen, (start_pos[0], start_pos[1] + top_h), (mx, my))
        if toast_timer > 0:
            msg = toast_font.render("Saved to SpencerDeck Home Screen!", True, (90, 255, 140))
            pygame.draw.rect(screen, (15, 20, 25), (W // 2 - msg.get_width() // 2 - 18, top_h + 16, msg.get_width() + 36, 48), border_radius=10)
            screen.blit(msg, (W // 2 - msg.get_width() // 2, top_h + 24))
        pygame.display.flip()

    pygame.quit(); sys.exit(0)

if __name__ == "__main__":
    main()
