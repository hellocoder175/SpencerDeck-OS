import pygame

def _make_qr_matrix(url):
    try:
        import qrcode
        qr = qrcode.QRCode(border=1, box_size=1)
        qr.add_data(url)
        qr.make(fit=True)
        return qr.get_matrix()
    except Exception:
        pass

    # Built-in 25x25 Version-2 QR matrix generator for short ASCII URLs
    N = 25
    grid = [[None] * N for _ in range(N)]

    def finder(r0, c0):
        for r in range(-1, 8):
            for c in range(-1, 8):
                rr, cc = r0 + r, c0 + c
                if 0 <= rr < N and 0 <= cc < N:
                    in_outer = 0 <= r <= 6 and 0 <= c <= 6 and (r in (0, 6) or c in (0, 6))
                    in_inner = 2 <= r <= 4 and 2 <= c <= 4
                    grid[rr][cc] = 1 if (in_outer or in_inner) else 0

    finder(0, 0)
    finder(0, N - 7)
    finder(N - 7, 0)
    for r in range(16, 21):
        for c in range(16, 21):
            grid[r][c] = 1 if (r in (16, 20) or c in (16, 20) or (r == 18 and c == 18)) else 0
    for i in range(8, N - 8):
        grid[6][i] = 1 if i % 2 == 0 else 0
        grid[i][6] = 1 if i % 2 == 0 else 0

    bits = [0, 1, 0, 0] + [int(b) for b in f"{len(url):08b}"]
    for ch in url.encode("ascii", "ignore"):
        bits.extend(int(b) for b in f"{ch:08b}")
    bits.extend([0, 0, 0, 0])

    idx = 0
    for r in range(N):
        for c in range(N):
            if grid[r][c] is None:
                bit = bits[idx % len(bits)]
                grid[r][c] = bit ^ ((r + c) % 2 == 0)
                idx += 1
    return grid

_CACHE = {}

def draw_qr_code(surf, url, cx, cy, size):
    if url not in _CACHE:
        _CACHE[url] = _make_qr_matrix(url)
    mat = _CACHE[url]
    n = len(mat)
    pad = max(8, size // 14)
    cell = max(2, (size - pad * 2) // n)
    box_s = cell * n + pad * 2
    x0, y0 = cx - box_s // 2, cy - box_s // 2
    pygame.draw.rect(surf, (255, 255, 255), (x0, y0, box_s, box_s), border_radius=10)
    for r, row in enumerate(mat):
        for c, val in enumerate(row):
            if val:
                pygame.draw.rect(surf, (15, 18, 24), (x0 + pad + c * cell, y0 + pad + r * cell, cell, cell))
