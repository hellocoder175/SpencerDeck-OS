import os
import json
import math
from datetime import datetime
import pygame

BLUEPRINTS_DIR = os.path.expanduser("~/blueprints")
os.makedirs(BLUEPRINTS_DIR, exist_ok=True)

TOOLS = [
    {"id": "line", "name": "Line / Wall", "key": "1"},
    {"id": "rect", "name": "Box / Cutout", "key": "2"},
    {"id": "circle", "name": "Button / Hole", "key": "3"},
    {"id": "label", "name": "Part Note", "key": "4"},
]

COLORS = [
    {"name": "Cyan", "rgb": (0, 220, 255)},
    {"name": "White", "rgb": (245, 248, 255)},
    {"name": "Amber", "rgb": (255, 195, 55)},
    {"name": "Red", "rgb": (245, 70, 85)},
    {"name": "Green", "rgb": (70, 225, 130)},
]

class BlueprintDoc:
    def __init__(self, grid_mm=5):
        self.grid_mm = grid_mm  # Each grid square = 5mm by default
        self.shapes = []        # List of dicts: {type, p1, p2, color, text}
        self.filename = "handheld_shell.json"

    def add_shape(self, stype, p1, p2, color, text=""):
        self.shapes.append({
            "type": stype,
            "p1": list(p1),
            "p2": list(p2),
            "color": list(color),
            "text": text
        })

    def undo(self):
        if self.shapes:
            self.shapes.pop()

    def save_json(self):
        path = os.path.join(BLUEPRINTS_DIR, self.filename)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"grid_mm": self.grid_mm, "shapes": self.shapes}, f, indent=2)
            return f"Saved: ~/blueprints/{self.filename}"
        except Exception as e:
            return f"Save error: {str(e)[:26]}"

    def load_latest(self):
        files = sorted([f for f in os.listdir(BLUEPRINTS_DIR) if f.endswith(".json")])
        if not files:
            return "No saved blueprints found in ~/blueprints"
        self.filename = files[-1]
        try:
            with open(os.path.join(BLUEPRINTS_DIR, self.filename), "r", encoding="utf-8") as f:
                data = json.load(f)
            self.grid_mm = data.get("grid_mm", 5)
            self.shapes = data.get("shapes", [])
            return f"Loaded: {self.filename}"
        except Exception as e:
            return f"Load error: {str(e)[:26]}"

    def export_png(self, surface):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = os.path.join(BLUEPRINTS_DIR, f"blueprint_{ts}.png")
        try:
            pygame.image.save(surface, out)
            return f"Exported PNG: ~/blueprints/blueprint_{ts}.png"
        except Exception:
            return "PNG export failed"
GRID_PX = 24  # Screen pixels per grid unit

def screen_to_grid(pos, pan_x, pan_y, snap=True):
    gx = (pos[0] - pan_x) / GRID_PX
    gy = (pos[1] - pan_y) / GRID_PX
    if snap:
        return (round(gx * 2) / 2.0, round(gy * 2) / 2.0)  # Half-grid snap (2.5mm precision)
    return (round(gx, 2), round(gy, 2))

def grid_to_screen(pt, pan_x, pan_y):
    return (int(pt[0] * GRID_PX + pan_x), int(pt[1] * GRID_PX + pan_y))

def draw_blueprint_shape(surf, shape, pan_x, pan_y, font, grid_mm, is_preview=False):
    stype = shape["type"]
    p1 = shape["p1"]
    p2 = shape["p2"]
    col = tuple(shape["color"])
    s1 = grid_to_screen(p1, pan_x, pan_y)
    s2 = grid_to_screen(p2, pan_x, pan_y)
    width = 2 if is_preview else 3

    if stype == "line":
        pygame.draw.line(surf, col, s1, s2, width)
        dist_mm = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) * grid_mm
        if dist_mm > 0:
            mid = ((s1[0] + s2[0]) // 2, (s1[1] + s2[1]) // 2 - 16)
            lbl = font.render(f"{dist_mm:.1f}mm", True, col)
            surf.blit(lbl, mid)

    elif stype == "rect":
        x, y = min(s1[0], s2[0]), min(s1[1], s2[1])
        w, h = abs(s2[0] - s1[0]), abs(s2[1] - s1[1])
        if w > 0 and h > 0:
            pygame.draw.rect(surf, col, (x, y, w, h), width=width)
            w_mm = abs(p2[0] - p1[0]) * grid_mm
            h_mm = abs(p2[1] - p1[1]) * grid_mm
            lbl = font.render(f"{w_mm:.0f}x{h_mm:.0f}mm", True, col)
            surf.blit(lbl, (x + 4, y - 18))

    elif stype == "circle":
        rad_px = int(math.hypot(s2[0] - s1[0], s2[1] - s1[1]))
        if rad_px > 1:
            pygame.draw.circle(surf, col, s1, rad_px, width=width)
            pygame.draw.line(surf, col, (s1[0] - 5, s1[1]), (s1[0] + 5, s1[1]), 1)
            pygame.draw.line(surf, col, (s1[0], s1[1] - 5), (s1[0], s1[1] + 5), 1)
            diam_mm = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) * grid_mm * 2
            lbl = font.render(f"�{diam_mm:.1f}mm", True, col)
            surf.blit(lbl, (s1[0] + rad_px + 6, s1[1] - 8))

    elif stype == "label":
        pygame.draw.circle(surf, col, s1, 4)
        txt = shape.get("text") or "Note"
        lbl = font.render(txt, True, col)
        surf.blit(lbl, (s1[0] + 8, s1[1] - 8))
def main():
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    W, H = screen.get_size()
    pygame.display.set_caption("SpencerCAD Blueprint")
    clock = pygame.time.Clock()

    f_hdr = pygame.font.SysFont("dejavusans", 18, bold=True)
    f_dim = pygame.font.SysFont("dejavusansmono", 14, bold=True)

    doc = BlueprintDoc(grid_mm=5)
    tool_idx = 0
    col_idx = 0
    snap_on = True
    pan_x, pan_y = 80.0, 90.0

    drag_start = None
    typing_note = False
    note_pos = (0, 0)
    note_text = ""
    toast = "1-4: Tools | C: Color | G: Snap | Z: Undo | S: Save | L: Load | P: PNG"
    toast_t = 6.0

    # Classic Blueprint Colors
    BG_BLUE = (14, 48, 92)
    GRID_MINOR = (24, 68, 122)
    GRID_MAJOR = (42, 98, 165)

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        if toast_t > 0:
            toast_t -= dt

        W, H = screen.get_size()
        mpos = pygame.mouse.get_pos()
        cur_grid = screen_to_grid(mpos, pan_x, pan_y, snap_on)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if typing_note:
                    if event.key == pygame.K_RETURN:
                        if note_text.strip():
                            doc.add_shape("label", note_pos, note_pos, COLORS[col_idx]["rgb"], note_text.strip())
                        typing_note = False
                        note_text = ""
                    elif event.key == pygame.K_ESCAPE:
                        typing_note = False
                        note_text = ""
                    elif event.key == pygame.K_BACKSPACE:
                        note_text = note_text[:-1]
                    elif event.unicode and event.unicode.isprintable():
                        note_text += event.unicode
                else:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        tool_idx = event.key - pygame.K_1
                    elif event.key == pygame.K_c:
                        col_idx = (col_idx + 1) % len(COLORS)
                    elif event.key == pygame.K_g:
                        snap_on = not snap_on
                        toast, toast_t = f"Grid Snap: {'ON' if snap_on else 'OFF'}", 2.0
                    elif event.key == pygame.K_z:
                        doc.undo()
                        toast, toast_t = "Undid last shape", 1.5
                    elif event.key == pygame.K_s:
                        toast, toast_t = doc.save_json(), 3.0
                    elif event.key == pygame.K_l:
                        toast, toast_t = doc.load_latest(), 3.0
                    elif event.key == pygame.K_p:
                        toast, toast_t = doc.export_png(screen), 3.5

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not typing_note:
                if mpos[1] > 48:
                    if TOOLS[tool_idx]["id"] == "label":
                        typing_note = True
                        note_pos = cur_grid
                        note_text = ""
                    else:
                        drag_start = cur_grid

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and drag_start:
                if cur_grid != drag_start:
                    doc.add_shape(TOOLS[tool_idx]["id"], drag_start, cur_grid, COLORS[col_idx]["rgb"])
                drag_start = None

        # Pan canvas with Arrow keys
        keys = pygame.key.get_pressed()
        if not typing_note:
            pan_spd = 280 * dt
            if keys[pygame.K_LEFT]: pan_x += pan_spd
            if keys[pygame.K_RIGHT]: pan_x -= pan_spd
            if keys[pygame.K_UP]: pan_y += pan_spd
            if keys[pygame.K_DOWN]: pan_y -= pan_spd

        # Draw blueprint grid
        screen.fill(BG_BLUE)
        ox = int(pan_x % GRID_PX)
        oy = int(pan_y % GRID_PX)
        for gx in range(ox, W, GRID_PX):
            is_maj = ((gx - int(pan_x)) // GRID_PX) % 5 == 0
            pygame.draw.line(screen, GRID_MAJOR if is_maj else GRID_MINOR, (gx, 48), (gx, H), 1)
        for gy in range(oy, H, GRID_PX):
            is_maj = ((gy - int(pan_y)) // GRID_PX) % 5 == 0
            pygame.draw.line(screen, GRID_MAJOR if is_maj else GRID_MINOR, (0, gy), (W, gy), 1)

        # Render saved shapes & active drag preview
        for sh in doc.shapes:
            draw_blueprint_shape(screen, sh, pan_x, pan_y, f_dim, doc.grid_mm)
        if drag_start:
            prev = {"type": TOOLS[tool_idx]["id"], "p1": drag_start, "p2": cur_grid, "color": COLORS[col_idx]["rgb"]}
            draw_blueprint_shape(screen, prev, pan_x, pan_y, f_dim, doc.grid_mm, is_preview=True)

        # Snap cursor reticle
        sx, sy = grid_to_screen(cur_grid, pan_x, pan_y)
        pygame.draw.circle(screen, COLORS[col_idx]["rgb"], (sx, sy), 4)

        # Top toolbar
        pygame.draw.rect(screen, (10, 32, 64), (0, 0, W, 48))
        t_name = TOOLS[tool_idx]["name"]
        c_name = COLORS[col_idx]["name"]
        hdr = f_hdr.render(f"SPENCERCAD  |  Tool: {t_name}  |  Color: {c_name}  |  Pos: {cur_grid[0]*5:.1f}, {cur_grid[1]*5:.1f}mm", True, (245, 248, 255))
        screen.blit(hdr, (16, 13))

        if typing_note:
            pygame.draw.rect(screen, (10, 32, 64), (W // 2 - 200, H // 2 - 28, 400, 56), border_radius=10)
            pygame.draw.rect(screen, (0, 220, 255), (W // 2 - 200, H // 2 - 28, 400, 56), width=2, border_radius=10)
            nt = f_hdr.render(f"Note: {note_text}_", True, (255, 255, 255))
            screen.blit(nt, (W // 2 - 184, H // 2 - 12))

        if toast_t > 0:
            ts = f_dim.render(toast, True, (255, 220, 80))
            screen.blit(ts, (16, H - 28))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
