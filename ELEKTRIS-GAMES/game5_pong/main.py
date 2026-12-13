"""Game 5: Pong Neon - kalahkan AI, pemain pertama yang mencapai 7 poin menang."""
import math
import os
import random
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import gfx, ui  # noqa: E402
from common.framework import BaseGame, run  # noqa: E402

W, H = ui.GAME_W, ui.GAME_H
PW, PH = 18, 120
MARGIN = 54
BALL_R = 10
WIN_SCORE = 7
P_COL, A_COL = (0, 255, 200), (255, 90, 110)


class PongGame(BaseGame):
    KEY = "pong"
    TITLE = "Pong Neon"
    HELP = "Stick atas / bawah: gerakkan paddle"
    ACCENT = (0, 255, 200)

    def build(self):
        s = gfx.vgradient(W, H, (12, 18, 44), (6, 8, 22)).copy()
        pygame.draw.circle(s, (26, 40, 92), (W // 2, H // 2), 110, 3)
        for y in range(10, H, 40):
            pygame.draw.rect(s, (36, 54, 118), (W // 2 - 3, y, 6, 22), border_radius=3)
        pygame.draw.rect(s, (30, 46, 100), (0, 0, W, 6))
        pygame.draw.rect(s, (30, 46, 100), (0, H - 6, W, 6))
        s.blit(gfx.glow(220, P_COL, 0.35), (-170, H // 2 - 220))
        s.blit(gfx.glow(220, A_COL, 0.35), (W - 270, H // 2 - 220))
        self.bg = s.convert()

    def on_reset(self):
        if not hasattr(self, "bg"):
            self.build()
        self.py = H / 2.0
        self.ay = H / 2.0
        self.ps = 0
        self.as_ = 0
        self.hit_p = 0.0
        self.hit_a = 0.0
        self.ai_off = 0.0
        self.serve(1)

    def serve(self, direction):
        self.bx, self.by = W / 2.0, H / 2.0
        self.speed = 540.0
        self.vx = self.vy = 0.0
        self.dir_next = direction
        self.serve_t = 1.1
        self.trail = []

    def launch(self):
        ang = random.uniform(-0.45, 0.45)
        self.vx = math.cos(ang) * self.speed * self.dir_next
        self.vy = math.sin(ang) * self.speed

    # ------------------------------------------------------------ logika
    def step(self, dt, ctl):
        self.hit_p = max(0.0, self.hit_p - dt * 4)
        self.hit_a = max(0.0, self.hit_a - dt * 4)

        # pemain
        self.py = gfx.clamp(self.py + ctl.axis_y(deadzone=0.15) * 680 * dt, PH / 2 + 8, H - PH / 2 - 8)

        # AI: mengikuti bola dengan kesalahan, makin cepat bila pemain unggul
        diff = self.ps - self.as_
        ai_speed = 400 + 38 * max(0, diff) + 10 * self.ps
        if self.vx > 0:
            target = self.by + self.ai_off
        else:
            target = H / 2
        d = target - self.ay
        self.ay += gfx.clamp(d, -ai_speed * dt, ai_speed * dt)
        self.ay = gfx.clamp(self.ay, PH / 2 + 8, H - PH / 2 - 8)

        if self.serve_t > 0:
            self.serve_t -= dt
            if self.serve_t <= 0:
                self.launch()
            return

        self.trail.append((self.bx, self.by))
        if len(self.trail) > 14:
            self.trail.pop(0)

        dist = math.hypot(self.vx, self.vy) * dt
        n = max(1, int(dist / 6) + 1)
        for _ in range(n):
            self.bx += self.vx * dt / n
            self.by += self.vy * dt / n
            if self.by < BALL_R + 6:
                self.by, self.vy = BALL_R + 6, abs(self.vy)
                self.fx.burst(self.bx, self.by, 4, (255, 255, 255), speed=120, life=0.25, size=3, gravity=0)
            elif self.by > H - BALL_R - 6:
                self.by, self.vy = H - BALL_R - 6, -abs(self.vy)
                self.fx.burst(self.bx, self.by, 4, (255, 255, 255), speed=120, life=0.25, size=3, gravity=0)
            if self.vx < 0 and self.paddle_hit(MARGIN, self.py, 1):
                self.bounce(self.py, 1)
                self.hit_p = 1.0
            elif self.vx > 0 and self.paddle_hit(W - MARGIN - PW, self.ay, -1):
                self.bounce(self.ay, -1)
                self.hit_a = 1.0
                self.ai_off = random.uniform(-PH * 0.42, PH * 0.42) * max(0.4, 1.3 - self.ps * 0.12)

        if self.bx < -30:
            self.goal(ai=True)
        elif self.bx > W + 30:
            self.goal(ai=False)

    def paddle_hit(self, px, pcy, side):
        if abs(self.by - pcy) > PH / 2 + BALL_R:
            return False
        if side == 1:
            return self.bx - BALL_R <= px + PW and self.bx >= px - 4
        return self.bx + BALL_R >= px and self.bx <= px + PW + 4

    def bounce(self, pcy, side):
        off = gfx.clamp((self.by - pcy) / (PH / 2), -1, 1)
        self.speed = min(1150.0, self.speed * 1.06)
        ang = off * math.radians(58)
        self.vx = math.cos(ang) * self.speed * side
        self.vy = math.sin(ang) * self.speed
        self.bx = (MARGIN + PW + BALL_R + 1) if side == 1 else (W - MARGIN - PW - BALL_R - 1)
        col = P_COL if side == 1 else A_COL
        self.fx.burst(self.bx, self.by, 12, [col, (255, 255, 255)], speed=260, life=0.4, size=5, gravity=0,
                      angle=0 if side == 1 else math.pi, spread=1.6)

    def goal(self, ai):
        if ai:
            self.as_ += 1
            col, x = A_COL, 8
            nxt = -1
        else:
            self.ps += 1
            col, x = P_COL, W - 8
            nxt = 1
            self.score += 100
        self.fx.burst(x, self.by, 40, [col, (255, 255, 255)], speed=420, life=0.9, size=7, gravity=200,
                      angle=0 if ai else math.pi, spread=2.4)
        self.shake = 0.25
        if self.ps >= WIN_SCORE:
            self.score += 500
            self.serve(nxt)
            self.win("KAMU MENANG!", f"Skor akhir {self.ps} - {self.as_}")
        elif self.as_ >= WIN_SCORE:
            self.serve(nxt)
            self.lose("AI MENANG", f"Skor akhir {self.ps} - {self.as_}", shake=0.0)
        else:
            self.serve(nxt)

    # ------------------------------------------------------------ gambar
    def draw_paddle(self, surf, x, cy, col, hit):
        r = pygame.Rect(int(x), int(cy - PH / 2), PW, PH)
        gfx.draw_glow(surf, r.center, 90, col, 0.5 + 0.5 * hit)
        pygame.draw.rect(surf, gfx.shade(col, 0.45), r.inflate(8, 8), border_radius=12)
        pygame.draw.rect(surf, gfx.lerp_color(col, (255, 255, 255), hit), r, border_radius=9)
        pygame.draw.rect(surf, (255, 255, 255), (r.x + 4, r.y + 8, 4, r.h - 16), border_radius=2)

    def render(self, surf):
        surf.blit(self.bg, (0, 0))
        ui.draw_text(surf, str(self.ps), 190, (30, 70, 80), (W // 2 - 190, H // 2), shadow=None)
        ui.draw_text(surf, str(self.as_), 190, (80, 36, 52), (W // 2 + 190, H // 2), shadow=None)

        self.draw_paddle(surf, MARGIN, self.py, P_COL, self.hit_p)
        self.draw_paddle(surf, W - MARGIN - PW, self.ay, A_COL, self.hit_a)

        for i, (x, y) in enumerate(self.trail):
            k = (i + 1) / len(self.trail)
            pygame.draw.circle(surf, gfx.lerp_color((20, 30, 70), (150, 200, 255), k), (int(x), int(y)), max(2, int(BALL_R * k)))
        gfx.draw_glow(surf, (self.bx, self.by), 46, (255, 255, 255), 0.6)
        pygame.draw.circle(surf, (255, 255, 255), (int(self.bx), int(self.by)), BALL_R)

        if self.serve_t > 0 and self.playing:  # cincin hitung mundur servis
            k = self.serve_t / 1.1
            pygame.draw.arc(surf, ui.GOLD, (int(self.bx) - 32, int(self.by) - 32, 64, 64),
                            math.pi / 2, math.pi / 2 + 6.283 * k, 4)

    def hud(self, surf):
        ui.draw_text(surf, "KAMU", 24, P_COL, (W // 2 - 190, 28))
        ui.draw_text(surf, "AI", 24, A_COL, (W // 2 + 190, 28))
        ui.draw_text(surf, f"Pertama {WIN_SCORE} poin menang", 20, ui.DIM, (W // 2, H - 24), shadow=None)


def main():
    return run(PongGame)


if __name__ == "__main__":
    main()
    pygame.quit()
