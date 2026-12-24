import os
import sys
import subprocess
import pygame
sys.path.insert(0, "/home/spencer")
from sd_qr import draw_qr_code

REMOTE_URL = "http://spencer.local:8095"

def start_stream_daemon():
    srv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stream_srv.py")
    subprocess.Popen(["pkill", "-f", "stream_srv.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.Popen(["/usr/bin/python3", srv_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    start_stream_daemon()

    info = pygame.display.Info()
    W, H = info.current_w, info.current_h
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    TS = min(44, H // 15)
    font_lg = pygame.font.SysFont("sans", int(TS * 0.85), bold=True)
    font_sm = pygame.font.SysFont("sans", int(TS * 0.50), bold=True)

    while True:
        clock.tick(30)
        screen.fill((16, 18, 28))

        t1 = font_lg.render("SpencerDeck Remote Play � LIVE STREAMING", True, (0, 235, 220))
        t2 = font_sm.render(f"Scan with iPhone Camera or open:  {REMOTE_URL}", True, (110, 245, 175))
        t3 = font_sm.render("Press [ESC] to return to Home & play any game on your iPhone!", True, (220, 225, 238))
        t4 = font_sm.render("Press [X] to stop Remote Play streaming", True, (255, 120, 130))

        screen.blit(t1, (W // 2 - t1.get_width() // 2, int(H * 0.10)))
        screen.blit(t2, (W // 2 - t2.get_width() // 2, int(H * 0.19)))
        draw_qr_code(screen, REMOTE_URL, W // 2, int(H * 0.50), int(min(260, H * 0.38)))
        screen.blit(t3, (W // 2 - t3.get_width() // 2, int(H * 0.76)))
        screen.blit(t4, (W // 2 - t4.get_width() // 2, int(H * 0.83)))

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                pygame.quit(); sys.exit(0)
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_x:
                subprocess.Popen(["pkill", "-f", "stream_srv.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                pygame.quit(); sys.exit(0)
        pygame.display.flip()

if __name__ == "__main__":
    main()