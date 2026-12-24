import math
import array
import pygame

class RetroAudio:
    def __init__(self):
        self.ok = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        except Exception:
            self.ok = False
        self.sfx = {}
        if self.ok:
            self._build()

    def _tone(self, f0, f1, dur, vol=0.3, square=True):
        rate = 22050
        n = int(rate * dur)
        buf = array.array("h")
        ph = 0.0
        for i in range(n):
            t = i / max(1, n)
            freq = f0 + (f1 - f0) * t
            ph += 2.0 * math.pi * freq / rate
            env = 1.0 - t * 0.85
            wave = (1.0 if math.sin(ph) >= 0 else -1.0) if square else math.sin(ph)
            buf.append(int(max(-32767, min(32767, wave * env * vol * 32767))))
        return pygame.mixer.Sound(buffer=buf)

    def _build(self):
        self.sfx["move"] = self._tone(440, 440, 0.05, 0.22, True)
        self.sfx["select"] = self._tone(587, 880, 0.09, 0.28, True)
        self.sfx["blip"] = self._tone(260, 250, 0.03, 0.16, True)
        self.sfx["hit"] = self._tone(180, 55, 0.22, 0.4, True)
        self.sfx["slash"] = self._tone(780, 140, 0.16, 0.35, False)
        self.sfx["heal"] = self._tone(523, 1046, 0.22, 0.3, False)
        self.sfx["spare"] = self._tone(659, 1318, 0.35, 0.32, False)

    def play(self, key):
        if self.ok and key in self.sfx:
            try:
                self.sfx[key].play()
            except Exception:
                pass
