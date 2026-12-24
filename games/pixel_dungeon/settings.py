import os

TILE_SIZE = 32
VIEW_W, VIEW_H = 26, 17
GRID_W, GRID_H = 120, 80
HUD_H = 54
SCORE_FILE = os.path.expanduser("~/dungeon_best.txt")

# (Name, Color, MaxHP, BaseATK, MaxWand, WandDmg)
CLASSES = [
    ("Warrior", (220, 70, 70), 26, 4, 2, 4),
    ("Mage",    (170, 80, 230), 18, 2, 5, 6),
    ("Rogue",   (60, 150, 240), 20, 3, 3, 4),
]

THEMES = [
    ((75, 80, 92), (38, 40, 48), (135, 130, 118), (65, 62, 58)),
    ((60, 75, 105), (30, 38, 55), (115, 125, 140), (55, 60, 70)),
    ((95, 60, 55), (48, 30, 28), (135, 105, 95), (68, 52, 48)),
]

# Equipment Catalog: (Kind, Name, StatVal, AbilityTag, ShortDesc)
GEAR_POOL = [
    ("wep", "Vampiric Blade", 4, "lifesteal", "+4 ATK | Heals +2 HP on hit"),
    ("wep", "Frost Brand",    5, "frost",     "+5 ATK | Freezes foe 2 turns"),
    ("wep", "Thunder Spear",  7, "shock",     "+7 ATK | Zaps nearby foes"),
    ("arm", "Leather Vest",   1, "def1",      "Blocks 1 dmg per hit"),
    ("arm", "Chainmail",      2, "def2",      "Blocks 2 dmg per hit"),
    ("arm", "Dragon Plate",   3, "dragon",    "Blocks 3 dmg & +6 Max HP"),
    ("art", "Ring of Might",  8, "might",     "+8 Max HP while worn"),
    ("art", "Boots of Haste", 0, "haste",     "2x Movement Speed"),
    ("art", "Arcane Orb",     0, "arcane",    "2x Faster Mana & Wand"),
    ("art", "Thorn Cloak",    2, "thorns",    "Deals 2 dmg to attackers"),
]

def load_best():
    return int(open(SCORE_FILE).read()) if os.path.exists(SCORE_FILE) else 1

def save_best(depth):
    best = max(depth, load_best())
    open(SCORE_FILE, "w").write(str(best))
    return best
