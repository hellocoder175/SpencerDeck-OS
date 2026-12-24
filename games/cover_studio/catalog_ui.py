import io
import json
import urllib.parse
import urllib.request
import pygame

API_HOST = "https://iconify.design"

def search_icon_catalog(query, size=140, limit=12):
    results = []
    try:
        q = urllib.parse.quote(query.strip() or "game", safe="")
        url = API_HOST + f"/search?query={q}&limit={limit}"
        req = urllib.request.Request(url, headers={"User-Agent": "SpencerDeck/2.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            icons = json.loads(resp.read().decode("utf-8")).get("icons", [])
        for icon_id in icons[:limit]:
            prefix, name = icon_id.split(":", 1)
            png_url = API_HOST + f"/{prefix}/{name}.png?color=%23ffffff&height={size}"
            req2 = urllib.request.Request(png_url, headers={"User-Agent": "SpencerDeck/2.0"})
            with urllib.request.urlopen(req2, timeout=8) as r2:
                raw = r2.read()
            if len(raw) > 150:
                surf = pygame.image.load(io.BytesIO(raw)).convert_alpha()
                results.append({"id": icon_id, "prefix": prefix, "name": name, "surf": pygame.transform.smoothscale(surf, (size, size))})
    except Exception:
        pass
    return results

def fetch_hi_res_icon(item, size=240):
    try:
        png_url = API_HOST + f"/{item['prefix']}/{item['name']}.png?color=%23ffffff&height={size}"
        req = urllib.request.Request(png_url, headers={"User-Agent": "SpencerDeck/2.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            surf = pygame.image.load(io.BytesIO(r.read())).convert_alpha()
            return pygame.transform.smoothscale(surf, (size, size))
    except Exception:
        return pygame.transform.smoothscale(item["surf"], (size, size))

def open_catalog_browser(screen, clock, W, H, TS, initial_query):
    font = pygame.font.SysFont("sans", int(TS * 0.65), bold=True)
    font_sm = pygame.font.SysFont("sans", int(TS * 0.44), bold=True)
    query, sel = initial_query, 0
    items = search_icon_catalog(query)

    while True:
        clock.tick(30)
        screen.fill((14, 16, 24))
        hdr = font.render(f"Picture Catalog: '{query}_'  (Type & [ENTER] Search/Pick, [ESC] Back)", True, (0, 235, 220))
        screen.blit(hdr, (W // 2 - hdr.get_width() // 2, 18))

        cols, rows = 4, 3
        cw, ch = min(190, (W - 140) // cols), min(165, (H - 160) // rows)
        gx0, gy0 = W // 2 - (cols * cw + (cols - 1) * 18) // 2, 76
        rects = []

        if not items:
            empty = font.render("Type a word (e.g. sword, bear, rocket, card) & press Enter!", True, (255, 160, 110))
            screen.blit(empty, (W // 2 - empty.get_width() // 2, H // 2))
        else:
            sel = sel % len(items)
            for idx, it in enumerate(items):
                r_idx, c_idx = divmod(idx, cols)
                rect = pygame.Rect(gx0 + c_idx * (cw + 18), gy0 + r_idx * (ch + 16), cw, ch)
                rects.append((idx, rect))
                pygame.draw.rect(screen, (28, 32, 46), rect, border_radius=12)
                if idx == sel:
                    pygame.draw.rect(screen, (0, 235, 220), rect.inflate(6, 6), 4, border_radius=14)
                ic = pygame.transform.smoothscale(it["surf"], (int(ch * 0.60), int(ch * 0.60)))
                screen.blit(ic, (rect.centerx - ic.get_width() // 2, rect.y + 12))
                lbl = font_sm.render(it["name"][:16], True, (215, 222, 235))
                screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.bottom - 28))

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: return None
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE: return None
                elif ev.key == pygame.K_LEFT and items: sel = (sel - 1) % len(items)
                elif ev.key == pygame.K_RIGHT and items: sel = (sel + 1) % len(items)
                elif ev.key == pygame.K_UP and items: sel = (sel - cols) % len(items)
                elif ev.key == pygame.K_DOWN and items: sel = (sel + cols) % len(items)
                elif ev.key == pygame.K_BACKSPACE: query = query[:-1]
                elif ev.key == pygame.K_RETURN:
                    if items and query == initial_query:
                        return fetch_hi_res_icon(items[sel])
                    initial_query = query
                    items = search_icon_catalog(query); sel = 0
                elif ev.unicode.isprintable() and len(query) < 24:
                    query += ev.unicode
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                for idx, rect in rects:
                    if rect.collidepoint(ev.pos):
                        return fetch_hi_res_icon(items[idx])
        pygame.display.flip()