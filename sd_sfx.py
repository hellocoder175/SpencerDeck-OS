import math
import array
import pygame

_CACHE = {}

def _tone(freq, dur=0.035, vol=0.22, slide=1.0):
    key = (freq, dur, vol, slide)
    if key in _CACHE:
        return _CACHE[key]
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        rate = 22050
        n = max(1, int(rate * dur))
        buf = array.array("h")
        for i in range(n):
            t = i / n
            f = freq * (1.0 + (slide - 1.0) * t)
            env = (1.0 - t) ** 1.5
            val = math.sin(2.0 * math.pi * f * (i / rate)) * env * vol
            buf.append(int(max(-32767, min(32767, val * 32767))))
        snd = pygame.mixer.Sound(buffer=buf)
        _CACHE[key] = snd
        return snd
    except Exception:
        return None

def play_tick():
    s = _tone(740, 0.025, 0.16, 1.15)
    if s:
        s.play()

def play_select():
    s = _tone(620, 0.055, 0.22, 1.45)
    if s:
        s.play()

def play_back():
    s = _tone(520, 0.05, 0.18, 0.72)
    if s:
        s.play()