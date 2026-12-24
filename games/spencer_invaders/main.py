import random
import pygame

ALIEN_ROWS = [
    {"pts": 40, "col": (235, 65, 85), "pattern": ["00111100", "01111110", "11011011", "11111111", "01011010", "10100101"]},
    {"pts": 20, "col": (0, 210, 240), "pattern": ["00100100", "00011000", "01111110", "11011011", "11111111", "01000010"]},
    {"pts": 10, "col": (65, 215, 115), "pattern": ["01111110", "11111111", "11011011", "11111111", "00111100", "01100110"]},
]

def build_pixel_sprite(pattern, color, scale=4):
    w, h = len(pattern[0]) * scale, len(pattern) * scale
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for r, row in enumerate(pattern):
        for c, ch in enumerate(row):
            if ch == "1":
                pygame.draw.rect(surf, color, (c * scale, r * scale, scale, scale))
    return surf

class Alien:
    def __init__(self, x, y, row_type):
        self.rect = pygame.Rect(x, y, 32, 24)
        self.pts = row_type["pts"]
        self.sprite = build_pixel_sprite(row_type["pattern"], row_type["col"], 4)

class PowerUp:
    def __init__(self, x, y, kind):
        self.rect = pygame.Rect(x - 10, y - 10, 20, 20)
        self.kind = kind  # "rapid" or "shield"

def spawn_wave(W, wave_num):
    aliens = []
    cols = min(10, 7 + wave_num // 2)
    spacing_x, spacing_y = 52, 42
    start_x = (W - (cols * spacing_x - 20)) // 2
    for r in range(4):
        rtype = ALIEN_ROWS[min(r, len(ALIEN_ROWS) - 1)]
        for c in range(cols):
            aliens.append(Alien(start_x + c * spacing_x, 72 + r * spacing_y, rtype))
    return aliens
class InvadersGame:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.player = pygame.Rect(W // 2 - 22, H - 56, 44, 22)
        self.lives = 3
        self.score = 0
        self.wave = 1
        self.aliens = spawn_wave(W, self.wave)
        self.alien_dir = 1
        self.alien_spd = 75.0
        self.p_bullets = []
        self.e_bullets = []
        self.powerups = []
        self.stars = [[random.randint(0, W), random.randint(0, H), random.randint(1, 3)] for _ in range(55)]
        self.shoot_cd = 0.0
        self.enemy_cd = 0.9
        self.rapid_timer = 0.0
        self.shield_hp = 0
        self.game_over = False

    def fire_player(self):
        if self.shoot_cd > 0 or self.game_over:
            return
        self.p_bullets.append(pygame.Rect(self.player.centerx - 3, self.player.top - 12, 6, 14))
        self.shoot_cd = 0.16 if self.rapid_timer > 0 else 0.36

    def update(self, dt, keys):
        for s in self.stars:
            s[1] += s[2] * 35 * dt
            if s[1] > self.H:
                s[0], s[1] = random.randint(0, self.W), 0

        if self.game_over:
            return

        self.shoot_cd = max(0.0, self.shoot_cd - dt)
        self.enemy_cd -= dt
        self.rapid_timer = max(0.0, self.rapid_timer - dt)

        spd = 360.0 * dt
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.x = max(20, int(self.player.x - spd))
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.x = min(self.W - self.player.w - 20, int(self.player.x + spd))
        if keys[pygame.K_SPACE] or keys[pygame.K_RETURN]:
            self.fire_player()

        # Move aliens
        edge_hit = False
        step = self.alien_spd * (1.0 + (40 - len(self.aliens)) * 0.025) * dt * self.alien_dir
        for a in self.aliens:
            a.rect.x += int(round(step))
            if a.rect.right >= self.W - 24 or a.rect.left <= 24:
                edge_hit = True
        if edge_hit:
            self.alien_dir *= -1
            for a in self.aliens:
                a.rect.y += 18
                if a.rect.bottom >= self.player.top:
                    self.game_over = True

        # Alien fire
        if self.enemy_cd <= 0 and self.aliens:
            shooter = random.choice(self.aliens)
            self.e_bullets.append(pygame.Rect(shooter.rect.centerx - 3, shooter.rect.bottom, 6, 14))
            self.enemy_cd = max(0.28, 1.15 - self.wave * 0.1)

        # Player bullets
        for b in self.p_bullets[:]:
            b.y -= int(540 * dt)
            if b.bottom < 0:
                self.p_bullets.remove(b)
                continue
            for a in self.aliens[:]:
                if b.colliderect(a.rect):
                    self.score += a.pts
                    if random.random() < 0.14:
                        self.powerups.append(PowerUp(a.rect.centerx, a.rect.centery, random.choice(["rapid", "shield"])))
                    self.aliens.remove(a)
                    if b in self.p_bullets:
                        self.p_bullets.remove(b)
                    break

        # Enemy bullets & powerups
        for eb in self.e_bullets[:]:
            eb.y += int(290 * dt)
            if eb.top > self.H:
                self.e_bullets.remove(eb)
            elif eb.colliderect(self.player):
                self.e_bullets.remove(eb)
                if self.shield_hp > 0:
                    self.shield_hp -= 1
                else:
                    self.lives -= 1
                    if self.lives <= 0:
                        self.game_over = True

        for p in self.powerups[:]:
            p.rect.y += int(150 * dt)
            if p.rect.top > self.H:
                self.powerups.remove(p)
            elif p.rect.colliderect(self.player):
                if p.kind == "rapid":
                    self.rapid_timer = 7.0
                else:
                    self.shield_hp = 2
                self.powerups.remove(p)

        if not self.aliens:
            self.wave += 1
            self.alien_spd += 14.0
            self.aliens = spawn_wave(self.W, self.wave)
def main():
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    W, H = screen.get_size()
    pygame.display.set_caption("Spencer Invaders")
    clock = pygame.time.Clock()

    f_big = pygame.font.SysFont("dejavusans", 28, bold=True)
    f_med = pygame.font.SysFont("dejavusans", 18, bold=True)

    game = InvadersGame(W, H)

    running = True
    while running:
        dt = min(0.05, clock.tick(60) / 1000.0)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game.game_over:
                    game = InvadersGame(W, H)

        game.update(dt, pygame.key.get_pressed())

        screen.fill((12, 14, 22))
        for sx, sy, sz in game.stars:
            pygame.draw.circle(screen, (140, 155, 190), (int(sx), int(sy)), sz)

        # Top HUD
        hud = f_med.render(f"SCORE: {game.score}    WAVE: {game.wave}    LIVES: {game.lives}    [ESC] EXIT", True, (0, 210, 240))
        screen.blit(hud, (24, 16))

        # Aliens, bullets & powerups
        for a in game.aliens:
            screen.blit(a.sprite, a.rect.topleft)
        for b in game.p_bullets:
            pygame.draw.rect(screen, (0, 240, 255), b, border_radius=3)
        for eb in game.e_bullets:
            pygame.draw.rect(screen, (255, 75, 85), eb, border_radius=3)
        for p in game.powerups:
            col = (245, 195, 50) if p.kind == "rapid" else (65, 215, 115)
            pygame.draw.circle(screen, col, p.rect.center, 10)

        # Player ship + shield
        px, py = game.player.centerx, game.player.top
        pygame.draw.polygon(screen, (240, 244, 250), [(px, py), (game.player.left, game.player.bottom), (game.player.right, game.player.bottom)])
        pygame.draw.rect(screen, (230, 0, 18), (px - 4, py + 8, 8, 12))
        if game.shield_hp > 0:
            pygame.draw.circle(screen, (65, 215, 115), game.player.center, 30, width=2)

        if game.game_over:
            over = f_big.render(f"GAME OVER  |  FINAL SCORE: {game.score}  |  [R] Restart", True, (255, 80, 95))
            screen.blit(over, (W // 2 - over.get_width() // 2, H // 2 - 20))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
