import random
import math
import pygame

class BulletBox:
    def __init__(self, W, H):
        self.W = W
        self.H = H
        self.box = pygame.Rect(W // 2 - 140, int(H * 0.44), 280, int(H * 0.30))
        self.hx = float(self.box.centerx)
        self.hy = float(self.box.centery)
        self.bullets = []
        self.timer = 0.0
        self.spawn_cd = 0.0

    def start_wave(self, stage):
        self.box = pygame.Rect(self.W // 2 - 140, int(self.H * 0.44), 280, int(self.H * 0.30))
        self.hx = float(self.box.centerx)
        self.hy = float(self.box.centery)
        self.bullets = []
        self.timer = 5.5
        self.spawn_cd = 0.25
        self.stage = stage

    def update(self, dt, keys, mouse_target):
        old_x, old_y = self.hx, self.hy
        spd = 230.0 * dt
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.hx -= spd
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.hx += spd
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.hy -= spd
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.hy += spd
        if mouse_target is not None:
            tx, ty = mouse_target
            self.hx += (tx - self.hx) * min(1.0, dt * 12)
            self.hy += (ty - self.hy) * min(1.0, dt * 12)

        pad = 14
        self.hx = max(self.box.left + pad, min(self.box.right - pad, self.hx))
        self.hy = max(self.box.top + pad, min(self.box.bottom - pad, self.hy))
        moved = math.hypot(self.hx - old_x, self.hy - old_y) > 0.6

        self.spawn_cd -= dt
        if self.spawn_cd <= 0:
            self.spawn_cd = 0.48 if self.stage == 0 else 0.38
            if self.stage == 0:
                side = random.choice([-1, 1])
                bx = self.box.left - 10 if side == 1 else self.box.right + 10
                by = random.randint(self.box.top + 18, self.box.bottom - 18)
                blue = random.random() < 0.28
                self.bullets.append({"x": bx, "y": by, "vx": side * 175, "vy": 0, "r": 10, "blue": blue})
            else:
                bx = random.randint(self.box.left + 16, self.box.right - 16)
                blue = random.random() < 0.25
                self.bullets.append({"x": bx, "y": self.box.top - 10, "vx": random.uniform(-45, 45), "vy": 185, "r": 10, "blue": blue})

        hit = False
        for b in self.bullets[:]:
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            if not self.box.inflate(60, 60).collidepoint(b["x"], b["y"]):
                self.bullets.remove(b)
                continue
            if math.hypot(b["x"] - self.hx, b["y"] - self.hy) < b["r"] + 8:
                if not b["blue"] or moved:
                    hit = True

        self.timer -= dt
        return hit, self.timer <= 0

    def draw(self, surf):
        pygame.draw.rect(surf, (10, 10, 14), self.box)
        pygame.draw.rect(surf, (255, 255, 255), self.box, 4)
        for b in self.bullets:
            col = (65, 210, 255) if b["blue"] else (255, 255, 255)
            pygame.draw.circle(surf, col, (int(b["x"]), int(b["y"])), b["r"])
