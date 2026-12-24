import random

# Camera Rooms:
# 0: CAM 1 - Show Stage
# 1: CAM 2 - Dining Hall
# 2: CAM 3 - West Hall (leads to Left Door)
# 3: CAM 4 - East Hall (leads to Right Door)
CAM_NAMES = [
    "CAM 1: Show Stage",
    "CAM 2: Dining Hall",
    "CAM 3: West Hall",
    "CAM 4: East Hall",
]

def create_animatronics(night):
    agg = min(10, 3 + night * 2)
    return [
        {"name": "Rusty",  "key": "bear",  "cam": 0, "at_door": None, "side": "left",  "agg": agg,     "timer": 0},
        {"name": "Static", "key": "bunny", "cam": 0, "at_door": None, "side": "right", "agg": agg + 1, "timer": 0},
        {"name": "Dash",   "key": "foxy",  "cam": 1, "at_door": None, "side": "left",  "agg": agg,     "timer": 0},
    ]

def update_animatronics(bots, dt, doors, sfx):
    for b in bots:
        b["timer"] += dt
        interval = max(2400, 6200 - b["agg"] * 350)
        if b["timer"] < interval:
            continue
        b["timer"] = 0

        if random.randint(1, 12) > b["agg"]:
            continue

        # If already standing right outside an office door
        if b["at_door"]:
            door_closed = doors[b["at_door"]]
            if door_closed:
                # Blocked by blast door! Retreats back into the halls
                b["at_door"] = None
                b["cam"] = 1
                sfx["steps"].play()
            else:
                # Door was left open -> Jumpscare!
                return b["key"]
        else:
            # Advance along their path toward the office
            if b["cam"] == 0:
                b["cam"] = 1
            elif b["cam"] == 1:
                b["cam"] = 2 if b["side"] == "left" else 3
            elif b["cam"] in (2, 3):
                b["at_door"] = b["side"]
                sfx["steps"].play()
    return None

def use_audio_lure(bots, target_cam, sfx):
    sfx["lure"].play()
    for b in bots:
        if not b["at_door"] and abs(b["cam"] - target_cam) <= 1:
            b["cam"] = target_cam
            b["timer"] = -2500  # Distracted for 2.5 extra seconds
