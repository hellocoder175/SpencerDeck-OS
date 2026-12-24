import random
import pygame

ITEMS_POOL = ["Scanner", "Overclock", "Ejector", "Battery"]
ITEM_DESC = {
    "Scanner": "Peek at the current shell",
    "Overclock": "Next Live shell deals 2 DMG",
    "Ejector": "Eject current shell safely",
    "Battery": "Restore +1 HP (max 4)"
}

class RouletteGame:
    def __init__(self):
        self.max_hp = 4
        self.p_hp = 4
        self.b_hp = 4
        self.p_items = []
        self.b_items = []
        self.chamber = []
        self.round_num = 0
        self.turn = "player"
        self.damage_mult = 1
        self.peeked_shell = None
        self.log = "Welcome to Spencer Roulette! Beat Bob."
        self.bob_timer = 0.0
        self.winner = None
        self.start_round()

    def start_round(self):
        self.round_num += 1
        total = random.randint(3, 6)
        live = random.randint(1, total - 1)
        blank = total - live
        self.chamber = ["LIVE"] * live + ["BLANK"] * blank
        random.shuffle(self.chamber)
        self.damage_mult = 1
        self.peeked_shell = None
        for _ in range(2):
            if len(self.p_items) < 4:
                self.p_items.append(random.choice(ITEMS_POOL))
            if len(self.b_items) < 4:
                self.b_items.append(random.choice(ITEMS_POOL))
        self.turn = "player"
        self.log = f"Round {self.round_num}: Loaded {live} LIVE, {blank} BLANK."

    def use_item(self, who, idx):
        inv = self.p_items if who == "player" else self.b_items
        if idx < 0 or idx >= len(inv) or not self.chamber:
            return
        item = inv.pop(idx)
        name = "You" if who == "player" else "Bob"

        if item == "Scanner":
            shell = self.chamber[-1]
            if who == "player":
                self.peeked_shell = shell
                self.log = f"Scanner: Current shell is {shell}!"
            else:
                self.peeked_shell = shell
                self.log = "Bob scanned the chamber and smirked..."
        elif item == "Overclock":
            self.damage_mult = 2
            self.log = f"{name} used Overclock! Next LIVE deals 2 DMG."
        elif item == "Ejector":
            ejected = self.chamber.pop()
            self.peeked_shell = None
            self.log = f"{name} ejected a {ejected} shell!"
            if not self.chamber and not self.winner:
                self.start_round()
        elif item == "Battery":
            if who == "player":
                self.p_hp = min(self.max_hp, self.p_hp + 1)
            else:
                self.b_hp = min(self.max_hp, self.b_hp + 1)
            self.log = f"{name} used Battery (+1 HP)."

    def fire(self, shooter, target):
        if not self.chamber or self.winner:
            return
        shell = self.chamber.pop()
        self.peeked_shell = None
        dmg = self.damage_mult
        self.damage_mult = 1
        s_name = "You" if shooter == "player" else "Bob"
        t_name = "yourself" if shooter == target else ("Bob" if target == "bob" else "you")

        if shell == "LIVE":
            if target == "player":
                self.p_hp = max(0, self.p_hp - dmg)
            else:
                self.b_hp = max(0, self.b_hp - dmg)
            self.log = f"BANG! {s_name} shot {t_name} with LIVE (-{dmg} HP)!"
            self.turn = "bob" if shooter == "player" else "player"
        else:
            self.log = f"*CLICK* {s_name} fired a BLANK at {t_name}."
            if shooter == target:
                self.log += " Extra turn!"
            else:
                self.turn = "bob" if shooter == "player" else "player"

        if self.p_hp <= 0:
            self.winner = "BOB"
            self.log = "BOB WINS! Press [R] to rematch."
        elif self.b_hp <= 0:
            self.winner = "SPENCER"
            self.log = "YOU DEFEATED BOB! Press [R] to play again."
        elif not self.chamber:
            self.start_round()
        elif self.turn == "bob":
            self.bob_timer = 1.1
    def update_bob(self, dt):
        if self.turn != "bob" or self.winner:
            return
        self.bob_timer -= dt
        if self.bob_timer > 0:
            return

        # Bob uses useful items first
        if self.b_hp < self.max_hp and "Battery" in self.b_items:
            self.use_item("bob", self.b_items.index("Battery"))
            self.bob_timer = 0.9
            return

        live_cnt = self.chamber.count("LIVE")
        total_cnt = len(self.chamber)
        live_prob = live_cnt / total_cnt if total_cnt else 0.0

        if self.peeked_shell is None and "Scanner" in self.b_items and 0 < live_prob < 1:
            self.use_item("bob", self.b_items.index("Scanner"))
            self.bob_timer = 0.9
            return

        known = self.peeked_shell
        if known == "LIVE" or (known is None and live_prob >= 0.5):
            if "Overclock" in self.b_items and self.damage_mult == 1:
                self.use_item("bob", self.b_items.index("Overclock"))
                self.bob_timer = 0.8
                return
            self.fire("bob", "player")
        else:
            self.fire("bob", "bob")
def draw_hp_bar(surf, x, y, hp, max_hp, color):
    for i in range(max_hp):
        col = color if i < hp else (55, 60, 72)
        pygame.draw.rect(surf, col, (x + i * 36, y, 30, 16), border_radius=4)

def main():
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    W, H = screen.get_size()
    pygame.display.set_caption("Spencer Roulette")
    clock = pygame.time.Clock()

    f_big = pygame.font.SysFont("dejavusans", 28, bold=True)
    f_med = pygame.font.SysFont("dejavusans", 20, bold=True)
    f_sm = pygame.font.SysFont("dejavusans", 16)

    game = RouletteGame()

    running = True
    while running:
        dt = clock.tick(30) / 1000.0
        game.update_bob(dt)

        # Button rects
        btn_bob = pygame.Rect(W // 2 - 210, H // 2 + 25, 195, 52)
        btn_self = pygame.Rect(W // 2 + 15, H // 2 + 25, 195, 52)
        item_rects = [pygame.Rect(40 + i * 175, H - 105, 162, 68) for i in range(4)]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    game = RouletteGame()
                elif game.turn == "player" and not game.winner:
                    if event.key == pygame.K_1: game.fire("player", "bob")
                    elif event.key == pygame.K_2: game.fire("player", "player")
                    elif event.key in (pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_t):
                        idx = [pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_t].index(event.key)
                        game.use_item("player", idx)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game.turn == "player" and not game.winner:
                    if btn_bob.collidepoint(event.pos):
                        game.fire("player", "bob")
                    elif btn_self.collidepoint(event.pos):
                        game.fire("player", "player")
                    for idx, r in enumerate(item_rects):
                        if r.collidepoint(event.pos) and idx < len(game.p_items):
                            game.use_item("player", idx)

        screen.fill((20, 22, 28))
        # Top Bob panel
        pygame.draw.rect(screen, (34, 38, 48), (30, 20, W - 60, 110), border_radius=12)
        screen.blit(f_big.render("DEALER: BOB AI", True, (0, 195, 227)), (50, 32))
        draw_hp_bar(screen, 50, 74, game.b_hp, game.max_hp, (230, 50, 60))
        b_inv_txt = "Bob's Items: " + (", ".join(game.b_items) if game.b_items else "None")
        screen.blit(f_sm.render(b_inv_txt, True, (175, 185, 200)), (50, 102))

        # Center table & shell info
        table = pygame.Rect(30, 148, W - 60, H - 300)
        pygame.draw.rect(screen, (28, 46, 38), table, border_radius=16)
        pygame.draw.rect(screen, (60, 110, 88), table, width=3, border_radius=16)

        rem = len(game.chamber)
        live_c = game.chamber.count("LIVE")
        blank_c = game.chamber.count("BLANK")
        stat_str = f"CHAMBER: {rem} SHELLS  ({live_c} LIVE  |  {blank_c} BLANK)"
        st_surf = f_med.render(stat_str, True, (240, 244, 248))
        screen.blit(st_surf, (W // 2 - st_surf.get_width() // 2, 168))

        if game.peeked_shell and game.turn == "player":
            pk = f_med.render(f"[SCANNER]: NEXT IS {game.peeked_shell}", True, (255, 220, 70))
            screen.blit(pk, (W // 2 - pk.get_width() // 2, 200))

        log_surf = f_med.render(game.log, True, (255, 235, 130))
        screen.blit(log_surf, (W // 2 - log_surf.get_width() // 2, H // 2 - 25))

        if game.turn == "player" and not game.winner:
            pygame.draw.rect(screen, (210, 45, 55), btn_bob, border_radius=10)
            pygame.draw.rect(screen, (45, 135, 195), btn_self, border_radius=10)
            screen.blit(f_med.render("[1] SHOOT BOB", True, (255, 255, 255)), (btn_bob.x + 22, btn_bob.y + 14))
            screen.blit(f_med.render("[2] SHOOT SELF", True, (255, 255, 255)), (btn_self.x + 18, btn_self.y + 14))

        # Bottom Spencer panel & items
        screen.blit(f_med.render("SPENCER HP:", True, (240, 244, 248)), (40, H - 140))
        draw_hp_bar(screen, 190, H - 137, game.p_hp, game.max_hp, (65, 200, 110))
        esc = f_sm.render("[R] Restart   [ESC] Exit to SpencerDeck", True, (150, 160, 175))
        screen.blit(esc, (W - esc.get_width() - 40, H - 138))

        hotkeys = ["Q", "W", "E", "T"]
        for i, r in enumerate(item_rects):
            pygame.draw.rect(screen, (38, 42, 54), r, border_radius=8)
            if i < len(game.p_items):
                it = game.p_items[i]
                pygame.draw.rect(screen, (0, 195, 227), r, width=2, border_radius=8)
                screen.blit(f_med.render(f"[{hotkeys[i]}] {it}", True, (245, 245, 250)), (r.x + 10, r.y + 10))
                screen.blit(f_sm.render(ITEM_DESC[it][:22], True, (165, 175, 190)), (r.x + 10, r.y + 40))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
