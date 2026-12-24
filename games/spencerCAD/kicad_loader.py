import os
import re
import pygame

def _tokenize(text):
    text = re.sub(r'"([^"]*)"', lambda m: m.group(0).replace(" ", "\x00"), text)
    tokens = re.findall(r'\(|\)|[^\s()]+', text)
    return [t.replace("\x00", " ").strip('"') for t in tokens]

def _parse_sexpr(tokens, idx=0):
    lst = []
    while idx < len(tokens):
        tok = tokens[idx]
        if tok == "(":
            sub, idx = _parse_sexpr(tokens, idx + 1)
            lst.append(sub)
        elif tok == ")":
            return lst, idx + 1
        else:
            lst.append(tok)
            idx += 1
    return lst, idx

def load_kicad_sym_file(filepath):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        tree, _ = _parse_sexpr(_tokenize(f.read()))
    symbols = {}
    if not tree or tree[0][0] != "kicad_symbol_lib":
        return symbols

    for node in tree[0][1:]:
        if isinstance(node, list) and len(node) >= 2 and node[0] == "symbol":
            sym_name = node[1]
            rects, lines, circles, pins = [], [], [], []
            def walk(sub):
                if not isinstance(sub, list) or not sub:
                    return
                tag = sub[0]
                if tag == "rectangle":
                    s = next((x[1:] for x in sub if isinstance(x, list) and x[0] == "start"), None)
                    e = next((x[1:] for x in sub if isinstance(x, list) and x[0] == "end"), None)
                    if s and e:
                        rects.append((float(s[0]), float(s[1]), float(e[0]), float(e[1])))
                elif tag == "polyline":
                    pts_node = next((x[1:] for x in sub if isinstance(x, list) and x[0] == "pts"), [])
                    pts = [(float(p[1]), float(p[2])) for p in pts_node if isinstance(p, list) and p[0] == "xy"]
                    if len(pts) >= 2:
                        lines.append(pts)
                elif tag == "circle":
                    c = next((x[1:] for x in sub if isinstance(x, list) and x[0] == "center"), None)
                    r = next((x[1] for x in sub if isinstance(x, list) and x[0] == "radius"), None)
                    if c and r:
                        circles.append((float(c[0]), float(c[1]), float(r)))
                elif tag == "pin":
                    at = next((x[1:] for x in sub if isinstance(x, list) and x[0] == "at"), None)
                    ln = next((x[1] for x in sub if isinstance(x, list) and x[0] == "length"), "2.54")
                    if at:
                        pins.append((float(at[0]), float(at[1]), float(at[2]) if len(at) > 2 else 0.0, float(ln)))
                for child in sub[1:]:
                    walk(child)
            walk(node)
            if rects or lines or circles or pins:
                symbols[sym_name] = {"rects": rects, "lines": lines, "circles": circles, "pins": pins}
    return symbols

def draw_kicad_symbol(surf, sym_data, cx, cy, px_per_mm=4.0, color=(0, 235, 220)):
    # KiCad uses Y-up in mm; Pygame uses Y-down in pixels
    for x0, y0, x1, y1 in sym_data["rects"]:
        rx = cx + min(x0, x1) * px_per_mm
        ry = cy - max(y0, y1) * px_per_mm
        rw = max(2, abs(x1 - x0) * px_per_mm)
        rh = max(2, abs(y1 - y0) * px_per_mm)
        pygame.draw.rect(surf, color, (rx, ry, rw, rh), 2)
    for pts in sym_data["lines"]:
        screen_pts = [(cx + x * px_per_mm, cy - y * px_per_mm) for x, y in pts]
        pygame.draw.lines(surf, color, False, screen_pts, 2)
    for x, y, r in sym_data["circles"]:
        pygame.draw.circle(surf, color, (int(cx + x * px_per_mm), int(cy - y * px_per_mm)), max(2, int(r * px_per_mm)), 2)
    for x, y, ang, length in sym_data["pins"]:
        px, py = cx + x * px_per_mm, cy - y * px_per_mm
        dx = length * px_per_mm if ang == 0 else (-length * px_per_mm if ang == 180 else 0)
        dy = -length * px_per_mm if ang == 90 else (length * px_per_mm if ang == 270 else 0)
        pygame.draw.line(surf, (255, 215, 70), (px, py), (px + dx, py + dy), 2)
        pygame.draw.circle(surf, (255, 80, 95), (int(px), int(py)), 3)