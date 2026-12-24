import os
import re
import sys
import json
import math
from datetime import datetime
import pygame

RESPONSES_PATH = os.path.expanduser("~/bob_responses.json")
MEMORY_PATH = os.path.expanduser("~/bob_ai_memory.json")
GAMES_DIR = "/home/spencer/games"

DEFAULT_RESPONSES = [
    {"q": "hello hi hey bob greetings", "a": "Hey Spencer! Bob v1 online. Ask about your games, Pi stats, or teach me something new."},
    {"q": "who are you what is bob assistant", "a": "I am Bob, your local pure-Python TF-IDF and habit-learning assistant built for SpencerDeck."},
    {"q": "how do i teach you learn new fact train", "a": "Type 'teach: question => answer' and I will save it directly to ~/bob_responses.json."},
    {"q": "what games are installed library list games", "a": "ACTION:LIST_GAMES"},
    {"q": "system status cpu temp temperature memory ram pi stats", "a": "ACTION:SYS_STATS"},
    {"q": "what time is it date clock today", "a": "ACTION:TIME_NOW"},
    {"q": "what are my habits what do i ask most", "a": "ACTION:HABITS"},
    {"q": "reload refresh responses json", "a": "ACTION:RELOAD"},
    {"q": "shattered python dungeon piper roguelike", "a": "Shattered Python Dungeon is a 120x80 roguelike with 3 classes, Fog of War, spells, and your AI companion Piper."},
    {"q": "five nights at spencers fnaf horror", "a": "Five Nights at Spencer's features blast doors, hallway lights, 4 CCTV cameras with audio lures, and power management."},
    {"q": "spencerforge game maker editor level", "a": "SpencerForge lets you build tile-based platformers or top-down games and export them straight to /home/spencer/games/."}
]

class BobBrain:
    def __init__(self, resp_path=RESPONSES_PATH, mem_path=MEMORY_PATH):
        self.resp_path = resp_path
        self.mem_path = mem_path
        self.responses = list(DEFAULT_RESPONSES)
        self.memory = {"habits": {}, "history": []}
        self.load_all()

    def load_all(self):
        if os.path.exists(self.resp_path):
            try:
                with open(self.resp_path, "r", encoding="utf-8") as f:
                    self.responses = json.load(f).get("responses", list(DEFAULT_RESPONSES))
            except Exception:
                pass
        else:
            self.save_responses()

        if os.path.exists(self.mem_path):
            try:
                with open(self.mem_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self.memory["habits"] = loaded.get("habits", {})
                self.memory["history"] = loaded.get("history", [])[-50:]
            except Exception:
                pass
        else:
            self.save_memory()

    def save_responses(self):
        try:
            with open(self.resp_path, "w", encoding="utf-8") as f:
                json.dump({"responses": self.responses}, f, indent=2)
        except Exception:
            pass

    def save_memory(self):
        try:
            with open(self.mem_path, "w", encoding="utf-8") as f:
                json.dump(self.memory, f, indent=2)
        except Exception:
            pass

    def tokenize(self, text):
        return re.findall(r"[a-z0-9']+", text.lower())

    def compute_tfidf_match(self, query):
        q_tokens = self.tokenize(query)
        if not q_tokens:
            return None, 0.0
        docs = [self.tokenize(item["q"]) for item in self.responses]
        N = len(docs)
        df = {}
        for doc in docs:
            for term in set(doc):
                df[term] = df.get(term, 0) + 1

        def tfidf_vec(tokens):
            tf = {}
            for t in tokens:
                tf[t] = tf.get(t, 0) + 1
            vec = {}
            for t, count in tf.items():
                idf = math.log((N + 1) / (df.get(t, 0) + 1)) + 1.0
                vec[t] = (count / len(tokens)) * idf
            return vec

        q_vec = tfidf_vec(q_tokens)
        best_idx, best_score = -1, 0.0
        for idx, doc in enumerate(docs):
            if not doc:
                continue
            d_vec = tfidf_vec(doc)
            dot = sum(q_vec.get(k, 0.0) * d_vec.get(k, 0.0) for k in q_vec)
            norm_q = math.sqrt(sum(v * v for v in q_vec.values()))
            norm_d = math.sqrt(sum(v * v for v in d_vec.values()))
            score = dot / (norm_q * norm_d) if norm_q and norm_d else 0.0
            if score > best_score:
                best_score = score
                best_idx = idx
        if best_idx >= 0 and best_score >= 0.22:
            return self.responses[best_idx]["a"], best_score
        return None, best_score
    def record_habit(self, text):
        hour_bucket = f"{datetime.now().hour:02d}:00"
        words = [w for w in self.tokenize(text) if len(w) > 3]
        for w in words[:3]:
            self.memory["habits"][w] = self.memory["habits"].get(w, 0) + 1
        self.memory["history"].append({"t": hour_bucket, "msg": text})
        self.memory["history"] = self.memory["history"][-50:]
        self.save_memory()

    def scan_games(self):
        found = []
        if not os.path.isdir(GAMES_DIR):
            return found
        for folder in sorted(os.listdir(GAMES_DIR)):
            meta_file = os.path.join(GAMES_DIR, folder, "SpencerDeck_game.txt")
            if os.path.isfile(meta_file):
                name, verified = folder, False
                try:
                    with open(meta_file, "r", encoding="utf-8") as f:
                        for line in f:
                            if line.lower().startswith("name:"):
                                name = line.split(":", 1)[1].strip()
                            elif line.lower().startswith("verified:"):
                                verified = "true" in line.lower()
                except Exception:
                    pass
                if verified:
                    found.append(name)
        return found

    def get_pi_stats(self):
        temp = "N/A"
        try:
            with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
                temp = f"{int(f.read().strip()) / 1000.0:.1f}C"
        except Exception:
            pass
        mem = "N/A"
        try:
            with open("/proc/meminfo", "r") as f:
                lines = {l.split(":")[0]: int(l.split()[1]) for l in f if ":" in l}
            used = (lines["MemTotal"] - lines["MemAvailable"]) // 1024
            total = lines["MemTotal"] // 1024
            mem = f"{used}/{total} MB"
        except Exception:
            pass
        return f"Pi Temp: {temp} | RAM Used: {mem}"

    def respond(self, user_text):
        clean = user_text.strip()
        if not clean:
            return "Say something! Try 'stats', 'games', or 'teach: hi => hello'."

        if clean.lower().startswith("teach:") and "=>" in clean:
            q_part, a_part = clean[6:].split("=>", 1)
            q_part, a_part = q_part.strip(), a_part.strip()
            if q_part and a_part:
                self.responses.append({"q": q_part, "a": a_part})
                self.save_responses()
                return f"Saved to bob_responses.json! I'll remember '{q_part}'."

        self.record_habit(clean)
        ans, conf = self.compute_tfidf_match(clean)

        if ans == "ACTION:LIST_GAMES":
            games = self.scan_games()
            return "Verified SpencerDeck games: " + (", ".join(games) if games else "None found.")
        elif ans == "ACTION:SYS_STATS":
            return self.get_pi_stats()
        elif ans == "ACTION:TIME_NOW":
            return datetime.now().strftime("It is %I:%M %p on %A, %b %d, %Y.")
        elif ans == "ACTION:HABITS":
            if not self.memory["habits"]:
                return "No habits tracked yet�keep chatting with me!"
            top = sorted(self.memory["habits"].items(), key=lambda x: x[1], reverse=True)[:4]
            return "Top tracked topics: " + ", ".join(f"{k} ({v}x)" for k, v in top) + "."
        elif ans == "ACTION:RELOAD":
            self.load_all()
            return f"Reloaded {len(self.responses)} responses from bob_responses.json!"
        elif ans:
            return f"{ans} (conf: {int(conf * 100)}%)"

        return "I don't know that yet! Teach me with: teach: <question> => <answer>"
def wrap_text(text, font, max_w):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if font.size(test)[0] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def run_bob_ui():
    theme = "light" if "--theme=light" in sys.argv else "dark"

    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    W, H = screen.get_size()
    pygame.display.set_caption("Bob AI - SpencerDeck")
    clock = pygame.time.Clock()

    font_title = pygame.font.SysFont("dejavusans", 26, bold=True)
    font_msg = pygame.font.SysFont("dejavusans", 20)
    font_hint = pygame.font.SysFont("dejavusans", 16)

    brain = BobBrain()
    messages = [("Bob", "Bob v1 online! Try 'games', 'stats', 'habits', 'reload', or 'teach: q => a'. [ESC] to exit.")]
    input_text = ""

    if theme == "light":
        BG, CARD, TEXT, MUTED = (235, 238, 244), (255, 255, 255), (28, 32, 38), (110, 118, 130)
        ACCENT, USER_COL = (0, 150, 199), (230, 0, 18)
    else:
        BG, CARD, TEXT, MUTED = (24, 26, 32), (38, 42, 52), (242, 244, 248), (150, 158, 175)
        ACCENT, USER_COL = (0, 195, 227), (230, 0, 18)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_RETURN and input_text.strip():
                    user_msg = input_text.strip()
                    messages.append(("Spencer", user_msg))
                    messages.append(("Bob", brain.respond(user_msg)))
                    input_text = ""
                elif event.key == pygame.K_BACKSPACE:
                    input_text = input_text[:-1]
                elif event.unicode and event.unicode.isprintable():
                    input_text += event.unicode

        screen.fill(BG)
        pygame.draw.rect(screen, CARD, (0, 0, W, 56))
        screen.blit(font_title.render("BOB AI  |  SpencerDeck", True, ACCENT), (24, 14))
        esc_lbl = font_hint.render("[ESC] Back to SpencerDeck", True, MUTED)
        screen.blit(esc_lbl, (W - esc_lbl.get_width() - 24, 19))

        y = H - 88
        for sender, text in reversed(messages[-12:]):
            wrapped = wrap_text(text, font_msg, W - 120)
            box_h = len(wrapped) * 26 + 18
            if y - box_h < 68:
                break
            y -= box_h
            is_user = sender == "Spencer"
            box_x = 60 if is_user else 24
            pygame.draw.rect(screen, CARD, (box_x, y, W - 84, box_h), border_radius=10)
            pygame.draw.rect(screen, USER_COL if is_user else ACCENT, (box_x, y, 6, box_h), border_radius=3)
            for i, line in enumerate(wrapped):
                screen.blit(font_msg.render(line, True, TEXT), (box_x + 18, y + 9 + i * 26))
            y -= 10

        pygame.draw.rect(screen, CARD, (24, H - 68, W - 48, 48), border_radius=10)
        pygame.draw.rect(screen, ACCENT, (24, H - 68, W - 48, 48), width=2, border_radius=10)
        screen.blit(font_msg.render(f"> {input_text}_", True, TEXT), (40, H - 55))

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()

if __name__ == "__main__":
    run_bob_ui()
