import os
import subprocess
import pygame

class ShellSession:
    def __init__(self):
        self.cwd = os.path.expanduser("~")
        self.lines = [
            "SpencerDeck OS Terminal v1.0  (Raspberry Pi)",
            "Type any bash command (e.g., 'ls', 'neofetch', 'vcgencmd measure_temp').",
            "Type 'clear' to wipe screen, or 'exit' / [ESC] to return to SpencerDeck.",
            ""
        ]
        self.history = []
        self.hist_idx = 0

    def add_output(self, text, max_chars=96):
        for raw_line in text.splitlines():
            if not raw_line:
                self.lines.append("")
                continue
            while len(raw_line) > max_chars:
                self.lines.append(raw_line[:max_chars])
                raw_line = raw_line[max_chars:]
            self.lines.append(raw_line)
        self.lines = self.lines[-250:]

    def run(self, cmd):
        clean = cmd.strip()
        prompt = f"spencer@spencer:{os.path.basename(self.cwd) or '/'}$ {clean}"
        self.add_output(prompt)
        if not clean:
            return False

        self.history.append(clean)
        self.hist_idx = len(self.history)

        if clean in ("exit", "quit"):
            return True
        if clean == "clear":
            self.lines = []
            return False

        # Handle built-in 'cd' so working directory persists across commands
        if clean == "cd" or clean.startswith("cd "):
            target = os.path.expanduser(clean[3:].strip() or "~")
            new_dir = os.path.abspath(os.path.join(self.cwd, target))
            if os.path.isdir(new_dir):
                self.cwd = new_dir
            else:
                self.add_output(f"cd: {target}: No such file or directory")
            return False

        try:
            res = subprocess.run(
                clean,
                shell=True,
                cwd=self.cwd,
                capture_output=True,
                text=True,
                timeout=12
            )
            if res.stdout:
                self.add_output(res.stdout)
            if res.stderr:
                self.add_output(res.stderr)
        except subprocess.TimeoutExpired:
            self.add_output("[Command timed out after 12s]")
        except Exception as e:
            self.add_output(f"[Error: {e}]")
        return False
def main():
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    W, H = screen.get_size()
    pygame.display.set_caption("SpencerTerm")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("dejavusansmono", 17)
    f_hdr = pygame.font.SysFont("dejavusans", 16, bold=True)
    line_h = 22

    shell = ShellSession()
    current_input = ""
    scroll_offset = 0

    BG = (16, 18, 24)
    HDR = (28, 32, 42)
    CYAN = (0, 210, 240)
    GREEN = (65, 220, 120)
    TEXT = (232, 236, 244)

    running = True
    while running:
        clock.tick(30)
        W, H = screen.get_size()
        max_chars = max(40, (W - 48) // 10)
        visible_lines = max(5, (H - 104) // line_h)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_RETURN:
                    scroll_offset = 0
                    if shell.run(current_input):
                        running = False
                    current_input = ""
                elif event.key == pygame.K_BACKSPACE:
                    current_input = current_input[:-1]
                elif event.key == pygame.K_UP and shell.history:
                    shell.hist_idx = max(0, shell.hist_idx - 1)
                    current_input = shell.history[shell.hist_idx]
                elif event.key == pygame.K_DOWN and shell.history:
                    shell.hist_idx = min(len(shell.history), shell.hist_idx + 1)
                    current_input = shell.history[shell.hist_idx] if shell.hist_idx < len(shell.history) else ""
                elif event.key == pygame.K_PAGEUP:
                    scroll_offset = min(max(0, len(shell.lines) - visible_lines), scroll_offset + 5)
                elif event.key == pygame.K_PAGEDOWN:
                    scroll_offset = max(0, scroll_offset - 5)
                elif event.unicode and event.unicode.isprintable():
                    current_input += event.unicode
            elif event.type == pygame.MOUSEWHEEL:
                scroll_offset = max(0, min(max(0, len(shell.lines) - visible_lines), scroll_offset + event.y * 3))

        screen.fill(BG)
        pygame.draw.rect(screen, HDR, (0, 0, W, 44))
        hdr_txt = f_hdr.render(f"SPENCERTERM  |  {shell.cwd}", True, CYAN)
        esc_txt = f_hdr.render("[ESC] Back to SpencerDeck", True, (160, 168, 185))
        screen.blit(hdr_txt, (18, 12))
        screen.blit(esc_txt, (W - esc_txt.get_width() - 18, 12))

        # Render terminal output buffer
        end_idx = len(shell.lines) - scroll_offset
        start_idx = max(0, end_idx - visible_lines)
        y = 54
        for line in shell.lines[start_idx:end_idx]:
            col = GREEN if line.startswith("spencer@spencer:") else TEXT
            screen.blit(font.render(line[:max_chars], True, col), (18, y))
            y += line_h

        # Bottom prompt bar
        pygame.draw.rect(screen, HDR, (12, H - 46, W - 24, 36), border_radius=8)
        prompt_str = f"$ {current_input}_"
        screen.blit(font.render(prompt_str[-max_chars:], True, GREEN), (22, H - 38))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
