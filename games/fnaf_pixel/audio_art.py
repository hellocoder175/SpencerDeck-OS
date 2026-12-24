import math, random, pygame

def init_audio():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()

def make_tone(freqs, dur=0.06, vol=0.16, noise=False):
    sr, buf = 22050, bytearray()
    for f in freqs:
        for i in range(int(sr * dur)):
            if noise:
                val = random.randint(-12000, 12000)
            else:
                val = int(32767 * vol * (1 if math.sin(2 * math.pi * f * i / sr) >= 0 else -1))
            buf += val.to_bytes(2, "little", signed=True)
    return pygame.mixer.Sound(buffer=bytes(buf))

def build_assets():
    sfx = {
        "door":   make_tone([110, 75, 55], 0.08, 0.22),
        "light":  make_tone([420, 620], 0.03, 0.10),
        "cam":    make_tone([800, 500], 0.03, 0.12),
        "lure":   make_tone([523, 659, 784, 659], 0.07, 0.15),
        "steps":  make_tone([95, 80], 0.05, 0.14),
        "power":  make_tone([300, 200, 120, 65], 0.18, 0.22),
        "win":    make_tone([440, 554, 659, 880], 0.16, 0.18),
        "scare":  make_tone([140, 920, 110, 1050, 85], 0.14, 0.30, noise=True),
    }
    hum = make_tone([55, 58, 55, 52], 0.45, 0.05)

    def pixel_art(rows, pal, scale=14):
        s = pygame.Surface((len(rows[0]) * scale, len(rows) * scale), pygame.SRCALPHA)
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c in pal:
                    pygame.draw.rect(s, pal[c], (x * scale, y * scale, scale, scale))
        return s

    sprites = {
        "bear": pixel_art([
            ".BB....BB.",
            "BBBB..BBBB",
            ".BBBBBBBB.",
            ".BWBBBBWB.",
            ".BRBBBBBR.",
            ".BBBBBBBB.",
            "..BYYYYB..",
            ".BYYYYYYB.",
            ".BWBBBBWB.",
            "..BBBBBB..",
        ], {"B": (125, 72, 35), "Y": (195, 145, 90), "W": (255, 255, 255), "R": (235, 35, 35)}),

        "bunny": pixel_art([
            "..PP..PP..",
            "..PP..PP..",
            "..PP..PP..",
            ".PPPPPPPP.",
            ".PWPPPPWP.",
            ".PRPPPPRP.",
            ".PPPPPPPP.",
            "..PWWWWP..",
            ".PWPPPPWP.",
            "..PPPPPP..",
        ], {"P": (110, 75, 175), "W": (230, 230, 245), "R": (255, 40, 60)}),

        "foxy": pixel_art([
            "RR......RR",
            "RRR....RRR",
            ".RRRRRRRR.",
            ".RWRRRRBR.",
            ".RRRRRRRR.",
            "..RYYYYR..",
            ".RYYYYYYR.",
            ".RWWRRWWR.",
            "..RRRRRR..",
            "..........",
        ], {"R": (195, 55, 45), "Y": (235, 165, 95), "W": (255, 255, 255), "B": (20, 20, 25)}),
    }
    return sfx, hum, sprites
