import re

GENRES = ["platformer", "topdown", "shooter", "runner"]
THEMES = ["cyber_city", "dungeon_torch", "sunset_hills", "deep_space"]

DEFAULT_CONFIG = {
    "title": "My Forge Game",
    "age_rating": 3,
    "genre": "platformer",
    "theme": "cyber_city",
    "speed": 260,
    "jump_power": 520,
    "gravity": 1350,
    "double_jump": False,
    "dash_ability": False,
    "laser_blaster": False,
    "enemy_speed": 110,
    "win_coins": 0,  # 0 = reach goal anytime; >0 = collect N coins first
    "custom_code": (
        "# Custom Python Hook (runs 60x/sec)\n"
        "def on_frame(player, state, keys):\n"
        "    # Example: player['vx'] *= 1.02\n"
        "    pass\n"
    ),
    "nodons": [
        {"in": "D-Pad / WASD", "logic": "Move Physics", "out": "Hero Sprite"},
        {"in": "Coin Touch", "logic": "+100 Score", "out": "HUD Counter"},
    ]
}

def bob_process_prompt(prompt, cfg):
    """Translates plain English requests into No-Code settings, Nodon links, and Python code."""
    low = prompt.lower().strip()
    changes = []

    # 1. Genre switching
    if "top" in low or "rpg" in low or "zelda" in low:
        cfg["genre"] = "topdown"
        changes.append("Genre -> Top-Down RPG")
    elif "shoot" in low or "space" in low or "arena" in low:
        cfg["genre"] = "shooter"
        cfg["laser_blaster"] = True
        changes.append("Genre -> Arena Shooter + Blaster")
    elif "run" in low or "dash" in low or "endless" in low:
        cfg["genre"] = "runner"
        changes.append("Genre -> Endless Runner")
    elif "platform" in low or "jump" in low:
        cfg["genre"] = "platformer"
        changes.append("Genre -> Platformer")

    # 2. Visual Theme switching
    if "dungeon" in low or "dark" in low or "cave" in low:
        cfg["theme"] = "dungeon_torch"
        changes.append("Theme -> Dungeon Torch")
    elif "sunset" in low or "hill" in low or "mario" in low:
        cfg["theme"] = "sunset_hills"
        changes.append("Theme -> Sunset Hills")
    elif "space" in low or "star" in low:
        cfg["theme"] = "deep_space"
        changes.append("Theme -> Deep Space")
    elif "cyber" in low or "neon" in low:
        cfg["theme"] = "cyber_city"
        changes.append("Theme -> Cyber City")

    # 3. Abilities & Nodon Wiring
    if "double jump" in low:
        cfg["double_jump"] = True
        cfg["nodons"].append({"in": "Air [Space]", "logic": "2nd Impulse", "out": "Hero Jump"})
        changes.append("Wired Double-Jump Nodon")
    if "laser" in low or "gun" in low or "blaster" in low or "fire" in low:
        cfg["laser_blaster"] = True
        cfg["nodons"].append({"in": "[F / Click]", "logic": "Spawn Bolt", "out": "Laser Beam"})
        changes.append("Wired Laser Blaster Nodon")
    if "dash" in low or "turbo" in low:
        cfg["dash_ability"] = True
        cfg["nodons"].append({"in": "[Shift]", "logic": "Burst Vel", "out": "Dash Trail"})
        changes.append("Wired Turbo Dash Nodon")
    if "low grav" in low or "moon" in low or "float" in low:
        cfg["gravity"] = 680
        changes.append("Set Moon Gravity (680)")
    if "fast" in low or "speed" in low:
        nums = re.findall(r"\d+", low)
        cfg["speed"] = int(nums[0]) if nums else min(550, cfg["speed"] + 90)
        changes.append(f"Hero Speed -> {cfg['speed']}")
    if "coin" in low and ("all" in low or "collect" in low or "need" in low):
        nums = re.findall(r"\d+", low)
        cfg["win_coins"] = int(nums[0]) if nums else 3
        changes.append(f"Goal requires {cfg['win_coins']} coins")

    cfg["nodons"] = cfg["nodons"][-6:]
    sync_code_from_config(cfg)

    if changes:
        return "Bob updated: " + ", ".join(changes) + "!"
    return "Try: 'add double jump and lasers', 'make it a space shooter', or 'moon gravity'!"
def sync_code_from_config(cfg):
    """Generates clean, readable Python logic matching your No-Code & Nodon settings."""
    lines = [
        f"# Auto-Synced by Bob AI ({cfg['genre'].upper()} | {cfg['theme']})",
        "def on_frame(player, state, keys):",
    ]
    if cfg.get("dash_ability"):
        lines.append("    # Turbo Dash on Left Shift")
        lines.append("    if keys['dash']:")
        lines.append("        player['vx'] *= 1.65")
    if cfg.get("double_jump"):
        lines.append("    # Double-Jump enabled in air")
        lines.append("    player['max_jumps'] = 2")
    else:
        lines.append("    player['max_jumps'] = 1")
    if cfg.get("laser_blaster"):
        lines.append("    # Laser Blaster active on [F] or Click")
        lines.append("    state['blaster_ready'] = True")
    if cfg.get("win_coins", 0) > 0:
        lines.append(f"    # Portal unlocks at {cfg['win_coins']} coins")
        lines.append(f"    state['goal_unlocked'] = (state['coins'] >= {cfg['win_coins']})")
    if len(lines) == 2:
        lines.append("    pass")
    cfg["custom_code"] = "\n".join(lines) + "\n"
    return cfg["custom_code"]

def inject_custom_snippet(cfg, snippet_type):
    """Appends advanced Python behaviors directly into custom_code."""
    snippets = {
        "rainbow": "    player['glow_color'] = ((state['frame']*7)%255, (state['frame']*13)%255, 240)\n",
        "magnet": "    state['coin_magnet'] = True\n",
        "bouncy": "    if player['on_ground']: player['vy'] = -580\n",
    }
    code = cfg.get("custom_code", "")
    add = snippets.get(snippet_type, "")
    if add and add.strip() not in code:
        cfg["custom_code"] = code.rstrip() + "\n" + add
    return cfg["custom_code"]
