import math, pygame
from settings import TILE_SIZE, CLASSES

def init_audio():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()

def make_tone(freqs, dur=0.06, vol=0.14):
    sr, buf = 22050, bytearray()
    for f in freqs:
        for i in range(int(sr * dur)):
            val = int(32767 * vol * (1 if math.sin(2 * math.pi * f * i / sr) >= 0 else -1))
            buf += val.to_bytes(2, "little", signed=True)
    return pygame.mixer.Sound(buffer=bytes(buf))

def build_assets():
    sfx = {
        "hit":   make_tone([180, 110], 0.05),
        "zap":   make_tone([880, 520, 300], 0.04),
        "pick":  make_tone([520, 780], 0.06),
        "coin":  make_tone([980, 1320], 0.04, 0.12),
        "trap":  make_tone([160, 95, 70], 0.07, 0.18),
        "lvl":   make_tone([440, 554, 659, 880], 0.08),
        "alert": make_tone([600, 820], 0.04),
        "talk":  make_tone([420, 520, 480], 0.04, 0.1),
        "spell": make_tone([300, 600, 900, 1200], 0.05),
        "step":  make_tone([140], 0.02, 0.05),
    }
    bgm = make_tone([220, 261, 330, 293, 220, 196, 246, 261], 0.28, 0.06)

    def spr(rows, pal):
        s = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        p = TILE_SIZE // 8
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c in pal:
                    pygame.draw.rect(s, pal[c], (x * p, y * p, p, p))
        return s

    sprites = {
        "ally":   spr(["..CCCC..",".CCCCCC.",".CFFFFC.",".CFEEFC.","..TTTT..",".TTTTTT.",".T.TT.T.","..L..L.."], {"C":(40,210,190),"F":(245,210,175),"E":(20,20,30),"T":(60,235,210),"L":(90,60,40)}),
        "shop":   spr(["..YYYY..",".YYYYYY.",".YFFFFY.",".YFEEFY.","..GGGG..",".GGGGGG.",".G.GG.G.","..L..L.."], {"Y":(245,200,45),"F":(245,210,175),"E":(20,20,30),"G":(65,175,90),"L":(90,60,40)}),
        "brute":  spr(["........","..RRRR..",".RRRRRR.","RWRRRWRR","RBRRRBRR","RRRRRRRR",".RRRRRR.","R.R..R.R"], {"R":(215,55,55),"W":(255,255,255),"B":(20,20,20)}),
        "flank":  spr(["........","..OOOO..",".OOOOOO.","OWOOOOWO","OBOOOOBO","OOOOOOOO",".OOOOOO.","O.O..O.O"], {"O":(235,130,40),"W":(255,255,255),"B":(20,20,20)}),
        "boss":   spr([".Y.YY.Y.",".YYYYYY.","PPPPPPPP","PWPPPPWP","PBPPPPBP","PPPPPPPP","PPPPPPPP","PP.PP.PP"], {"P":(150,40,180),"Y":(250,215,50),"W":(255,255,255),"B":(20,20,20)}),
        "pot":    spr(["...CC...","...CC...","..GGGG..",".GGGGGG.",".GLLLLG.",".GGGGGG.","..GGGG..","........"], {"C":(180,130,70),"G":(50,210,110),"L":(180,255,200)}),
        "wep":    spr(["......SS",".....SS.","....SS..","...SS...",".GGSS...","..GG....",".H.GG...","H......."], {"S":(220,230,245),"G":(240,200,50),"H":(130,80,40)}),
        "arm":    spr([".SS..SS.","SSSSSSSS","SSSSSSSS",".SSSSSS.",".SYYYYs.",".SSSSSS.","..SSSS..","........"], {"S":(150,165,185),"Y":(240,200,60),"s":(120,135,155)}),
        "art":    spr(["........","..PPPP..",".PWWWWP.","PWPPPPWP","PWPPPPWP",".PWWWWP.","..PPPP..","........"], {"P":(180,70,240),"W":(255,220,255)}),
        "chest":  spr(["........",".BBBBBB.","BDDDDDDB","BYYLLYYB","BDDDDDDB","BDDDDDDB",".BBBBBB.","........"], {"B":(110,60,25),"D":(170,105,45),"Y":(245,205,50),"L":(255,245,150)}),
        "gold":   spr(["........","..YYYY..",".YLLLLY.",".YL..LY.",".YL..LY.",".YLLLLY.","..YYYY..","........"], {"Y":(240,190,35),"L":(255,245,140)}),
        "trap":   spr(["........",".R....R.","..R..R..","...RR...","...RR...","..R..R..",".R....R.","........"], {"R":(235,70,70)}),
        "key":    spr(["..YYYY..",".Y....Y.",".Y....Y.","..YYYY..","...YY...","...YYY..","...YY...","...YYY.."], {"Y":(250,215,60)}),
        "door":   spr(["BBBBBBBB","BDDDDDDB","BDYYYYDB","BDDDDDDB","BDDDDDDB","BDYYYYDB","BDDDDDDB","BBBBBBBB"], {"B":(110,65,30),"D":(150,95,45),"Y":(240,200,60)}),
        "stairs": spr(["DDDDDDDD","D......D","D.LLLL.D","D.L....D","D.LLLL.D","D....L.D","D.LLLL.D","DDDDDDDD"], {"D":(60,60,70),"L":(230,200,90)}),
    }
    heroes = [
        spr(["..BBBB..",".BBBBBB.",".BFFFFB.",".BFEEFB.","..BBBB..",".BBBBBB.",".B.BB.B.","..L..L.."],
            {"B": c[1], "F": (240, 200, 160), "E": (20, 20, 30), "L": (90, 60, 40)})
        for c in CLASSES
    ]
    return sfx, bgm, sprites, heroes
