import os
import sys
import json
import time
import pygame

NOTES_FILE = os.path.expanduser("~/spencer_notes.json")

def load_notes():
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    return data
        except Exception:
            pass
    return [{"title": "Welcome Note", "body": "Welcome to SpencerNotes!\nType game ideas, robot parts, or cheat codes here.\n\n[Ctrl+N]: New Note   [Ctrl+D]: Delete   [ESC]: Home"}]

def save_notes(notes):
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2)

def ensure_cover():
    if os.path.exists("cover.png"):
        return
    s = pygame.Surface((256, 256))
    s.fill((250, 210, 65))
    pygame.draw.rect(s, (248, 250, 255), (44, 32, 168, 192), border_radius=14)
    for y in range(74, 200, 28):
        pygame.draw.line(s, (120, 175, 240), (64, y), (192, y), 4)
    pygame.draw.polygon(s, (235, 75, 85), [(155, 165), (205, 115), (218, 128), (168, 178)])
    pygame.image.save(s, "cover.png")

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    ensure_cover()
    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font_lg = pygame.font.SysFont("sans", int(TS * 0.72), bold=True)
    font_tx = pygame.font.SysFont("monospace", int(TS * 0.56))
    font_sm = pygame.font.SysFont("sans", int(TS * 0.46), bold=True)

    notes = load_notes()
    idx, blink, toast, toast_t = 0, 0.0, "", 0.0
    side_w = max(210, int(W * 0.25))

    while True:
        dt = clock.tick(30) / 1000.0
        blink += dt
        toast_t = max(0.0, toast_t - dt)
        idx = idx % len(notes)
        cur = notes[idx]

        screen.fill((20, 22, 30))
        pygame.draw.rect(screen, (28, 32, 44), (0, 0, side_w, H))
        pygame.draw.line(screen, (60, 68, 88), (side_w, 0), (side_w, H), 2)

        new_btn = pygame.Rect(16, 16, side_w - 32, 42)
        pygame.draw.rect(screen, (0, 210, 195), new_btn, border_radius=10)
        nl = font_sm.render("+ New Note [Ctrl+N]", True, (15, 20, 28))
        screen.blit(nl, (new_btn.centerx - nl.get_width() // 2, new_btn.centery - nl.get_height() // 2))

        note_rects = []
        for i, n in enumerate(notes[:10]):
            r = pygame.Rect(14, 72 + i * 48, side_w - 28, 40)
            note_rects.append((i, r))
            pygame.draw.rect(screen, (48, 56, 78) if i == idx else (34, 38, 52), r, border_radius=8)
            first_line = (n["body"].splitlines()[0] if n["body"].strip() else f"Note {i + 1}")[:18]
            tl = font_sm.render(first_line, True, (245, 248, 255) if i == idx else (180, 188, 205))
            screen.blit(tl, (r.x + 12, r.centery - tl.get_height() // 2))

        # Editor Pane
        hdr = font_lg.render(f"SpencerNotes  ({len(cur['body'])} chars)", True, (255, 215, 75))
        screen.blit(hdr, (side_w + 24, 16))
        tip = font_sm.render("[Ctrl+N]: New   [Ctrl+D]: Delete   [Tab]: Next Note   [ESC]: Save & Home", True, (160, 170, 190))
        screen.blit(tip, (side_w + 24, H - TS - 10))

        raw_lines = cur["body"].split("\n")
        max_chars = max(24, (W - side_w - 60) // max(10, font_tx.size("A")[0]))
        wrapped = []
        for rl in raw_lines:
            while len(rl) > max_chars:
                wrapped.append(rl[:max_chars]); rl = rl[max_chars:]
            wrapped.append(rl)

        for li, line in enumerate(wrapped[-max(1, (H - 130) // int(TS * 0.72)):]):
            cursor = "|" if (li == len(wrapped) - 1 and int(blink * 2) % 2 == 0) else ""
            surf_l = font_tx.render(line + cursor, True, (242, 245, 250))
            screen.blit(surf_l, (side_w + 24, 68 + li * int(TS * 0.72)))

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                save_notes(notes); pygame.quit(); sys.exit(0)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if new_btn.collidepoint(ev.pos):
                    notes.append({"title": f"Note {len(notes) + 1}", "body": ""}); idx = len(notes) - 1; save_notes(notes)
                for i, r in note_rects:
                    if r.collidepoint(ev.pos): idx = i
            elif ev.type == pygame.KEYDOWN:
                ctrl = ev.mod & pygame.KMOD_CTRL
                if ev.key == pygame.K_ESCAPE:
                    save_notes(notes); pygame.quit(); sys.exit(0)
                elif ctrl and ev.key == pygame.K_n:
                    notes.append({"title": f"Note {len(notes) + 1}", "body": ""}); idx = len(notes) - 1; save_notes(notes)
                elif ctrl and ev.key == pygame.K_d and len(notes) > 1:
                    notes.pop(idx); idx = max(0, idx - 1); save_notes(notes)
                elif ev.key == pygame.K_TAB:
                    idx = (idx + 1) % len(notes)
                elif ev.key == pygame.K_BACKSPACE:
                    cur["body"] = cur["body"][:-1]; save_notes(notes)
                elif ev.key == pygame.K_RETURN:
                    cur["body"] += "\n"; save_notes(notes)
                elif ev.unicode and ev.unicode.isprintable() and not ctrl:
                    cur["body"] += ev.unicode; save_notes(notes)
        pygame.display.flip()

if __name__ == "__main__":
    main()