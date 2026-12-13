"""Game 1: Flappy Bird - terbang melewati pipa, makin lama makin sulit."""
import math
import os
import random
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import gfx, ui  # noqa: E402
from common.controller import BTN_A  # noqa: E402
from common.framework import BaseGame, run  # noqa: E402

W, H = ui.GAME_W, ui.GAME_H
GROUND_H = 70
PLAY_H = H - GROUND_H
PIPE_W = 96
CAP_H = 34
BIRD_X = 320
BIRD_R = 17
GRAVITY = 1650.0
FLAP = -520.0
SPACING = 400


class FlappyGame(BaseGame):
    KEY = "flappy"
    TITLE = "Flappy Bird"
    HELP = "Tekan A untuk mengepak sayap"
    ACCENT = (255, 205, 50)

    # ------------------------------------------------------------ aset (dibuat sekali)
    def build(self):
        self.sky = gfx.vgradient(W, PLAY_H, (70, 165, 255), (190, 232, 255))
        self.hills = []
        for col, base, amp, seed in (((150, 205, 200), 150, 50, 1), ((95, 180, 120), 90, 38, 2)):
            s = pygame.Surface((W, 220), pygame.SRCALPHA)
            rnd = random.Random(seed)
            p1, p2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
            pts = [(0, 220)]
            for x in range(0, W + 1, 20):
                y = 220 - base - amp * math.sin(x / W * 6.283 * 2 + p1) - amp * 0.5 * math.sin(x / W * 6.283 * 5 + p2)
                pts.append((x, y))
            pts.append((W, 220))
            pygame.draw.polygon(s, col, pts)
            self.hills.append(s.convert_alpha())
        self.cloud_sprites = []
        for sc in (0.7, 1.0, 1.4):
            s = pygame.Surface((int(190 * sc), int(90 * sc)), pygame.SRCALPHA)
            for dx, dy, r in ((50, 52, 34), (95, 38, 44), (140, 56, 32), (100, 62, 34), (70, 62, 30)):
                pygame.draw.circle(s, (255, 255, 255, 235), (int(dx * sc), int(dy * sc)), int(r * sc))
            self.cloud_sprites.append(s.convert_alpha())
        rnd = random.Random(5)
        self.clouds = [[rnd.uniform(0, W), rnd.uniform(30, 260), rnd.randrange(3), rnd.uniform(14, 34)] for _ in range(6)]
        self.birds = []
        for wing in range(3):
            s = pygame.Surface((64, 52), pygame.SRCALPHA)
            pygame.draw.ellipse(s, (30, 30, 40), (4, 6, 50, 40))
            pygame.draw.ellipse(s, (255, 214, 50), (6, 8, 46, 36))
            pygame.draw.ellipse(s, (255, 240, 170), (14, 24, 30, 16))
            wy = (6, 16, 26)[wing]
            pygame.draw.ellipse(s, (240, 165, 30), (8, wy, 26, 16))
            pygame.draw.ellipse(s, (255, 255, 255), (30, 12, 16, 16))
            pygame.draw.circle(s, (20, 20, 30), (40, 20), 4)
            pygame.draw.polygon(s, (255, 120, 40), [(48, 24), (62, 29), (48, 35)])
            self.birds.append(s.convert_alpha())

    # ------------------------------------------------------------ state
    def on_reset(self):
        if not hasattr(self, "sky"):
            self.build()
        self.y = 280.0
        self.vy = 0.0
        self.pipes = []
        self.scroll = 0.0
        self.last_center = PLAY_H / 2
        self.flap_t = 0.0

    @property
    def speed(self):
        return 260 + min(self.score * 7, 150)

    def gap(self):
        return max(158, 205 - self.score * 2)

    def spawn(self):
        gap = self.gap()
        lo, hi = 120 + gap / 2, PLAY_H - 120 - gap / 2
        c = gfx.clamp(self.last_center + random.uniform(-210, 210), lo, hi)
        self.last_center = c
        amp = min(55, max(0, (self.score - 6) * 7))
        self.pipes.append({"x": W + 60.0, "c": c, "gap": gap, "passed": False, "amp": amp,
                           "ph": random.uniform(0, 6.28), "cy": c})

    def pipe_rects(self, p):
        top = int(p["cy"] - p["gap"] / 2)
        bot = int(p["cy"] + p["gap"] / 2)
        x = int(p["x"])
        return [pygame.Rect(x, 0, PIPE_W, top), pygame.Rect(x - 6, top - CAP_H, PIPE_W + 12, CAP_H),
                pygame.Rect(x, bot, PIPE_W, PLAY_H - bot), pygame.Rect(x - 6, bot, PIPE_W + 12, CAP_H)]

    # ------------------------------------------------------------ logika
    def idle(self, dt):
        for c in self.clouds:
            c[0] = (c[0] - c[3] * dt) % (W + 200)
        if self.over:
            if self.y < PLAY_H - BIRD_R:
                self.vy += GRAVITY * dt
                self.y = min(PLAY_H - BIRD_R, self.y + self.vy * dt)
        else:  # hitung mundur: burung melayang
            self.scroll += 120 * dt
            self.y = 280 + math.sin(self.t * 5) * 9
            self.vy = 0

    def step(self, dt, ctl):
        for c in self.clouds:
            c[0] = (c[0] - c[3] * dt) % (W + 200)
        if ctl.button_pressed(BTN_A):
            self.vy = FLAP
            self.flap_t = 0.25
            self.fx.burst(BIRD_X - 18, self.y + 10, 5, [(255, 255, 255), (215, 238, 255)], speed=110,
                          life=0.45, size=6, gravity=0, angle=math.pi * 0.85, spread=1.0)
        self.flap_t = max(0.0, self.flap_t - dt)
        self.vy += GRAVITY * dt
        self.y += self.vy * dt
        if self.y < BIRD_R:
            self.y, self.vy = BIRD_R, 0.0
        self.scroll += self.speed * dt

        if not self.pipes or self.pipes[-1]["x"] < W - SPACING:
            self.spawn()

        for p in self.pipes:
            p["x"] -= self.speed * dt
            p["cy"] = p["c"] + p["amp"] * math.sin(self.t * 1.7 + p["ph"])
            if not p["passed"] and p["x"] + PIPE_W < BIRD_X - BIRD_R:
                p["passed"] = True
                self.score += 1
                self.floats.add(BIRD_X + 40, self.y - 40, "+1", (255, 255, 255), 34)
                self.fx.burst(BIRD_X, self.y, 8, [(255, 220, 60), (255, 255, 255)], speed=160, life=0.5, size=4, gravity=0)
            if any(gfx.circle_hits_rect(BIRD_X, self.y, BIRD_R - 2, r) for r in self.pipe_rects(p)):
                self.crash()
        self.pipes = [p for p in self.pipes if p["x"] > -PIPE_W - 20]

        if self.y + BIRD_R >= PLAY_H:
            self.y = PLAY_H - BIRD_R
            self.crash()

    def crash(self):
        if self.over:
            return
        self.fx.burst(BIRD_X, self.y, 26, [(255, 214, 50), (255, 255, 255), (240, 140, 30)], speed=320, life=0.8, size=6, gravity=500)
        self.vy = -200
        self.lose("GAME OVER", f"Kamu melewati {self.score} pipa")

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        surf.blit(self.sky, (0, 0))
        gfx.draw_glow(surf, (1050, 90), 170, (255, 240, 170), 0.9)
        pygame.draw.circle(surf, (255, 248, 200), (1050, 90), 44)
        for c in self.clouds:
            surf.blit(self.cloud_sprites[c[2]], (int(c[0]) - 100, int(c[1])))
        for i, hill in enumerate(self.hills):
            off = int(self.scroll * (0.06, 0.16)[i]) % W
            y = PLAY_H - 220 + (0, 14)[i]
            surf.blit(hill, (-off, y))
            surf.blit(hill, (W - off, y))

        for p in self.pipes:
            self.draw_pipe(surf, p)

        # tanah bergerak
        pygame.draw.rect(surf, (214, 184, 100), (0, PLAY_H, W, GROUND_H))
        off = int(self.scroll) % 48
        for x in range(-48, W + 48, 48):
            pygame.draw.polygon(surf, (196, 162, 82), [(x - off, PLAY_H + 18), (x - off + 24, PLAY_H + 18),
                                                       (x - off + 8, H), (x - off - 16, H)])
        pygame.draw.rect(surf, (96, 200, 64), (0, PLAY_H, W, 18))
        pygame.draw.rect(surf, (140, 232, 96), (0, PLAY_H, W, 5))
        pygame.draw.line(surf, (60, 130, 40), (0, PLAY_H + 18), (W, PLAY_H + 18), 3)

        # burung
        fast = self.flap_t > 0 or self.intro > 0
        frame = int(self.t * (22 if self.flap_t > 0 else 8 if fast else 3)) % 3 if not self.over else 1
        ang = gfx.clamp(-self.vy * 0.07, -28, 80) if not (self.intro > 0) else 0
        spr = pygame.transform.rotate(self.birds[frame], ang)
        surf.blit(spr, spr.get_rect(center=(BIRD_X, int(self.y))))

    def draw_pipe(self, surf, p):
        top = int(p["cy"] - p["gap"] / 2)
        bot = int(p["cy"] + p["gap"] / 2)
        x = int(p["x"])
        dark, mid, light, edge = (52, 150, 44), (88, 200, 62), (150, 236, 104), (28, 90, 30)
        for (y0, y1, cap_y) in ((0, top, top - CAP_H), (bot, PLAY_H, bot)):
            body = pygame.Rect(x, y0, PIPE_W, y1 - y0)
            pygame.draw.rect(surf, mid, body)
            pygame.draw.rect(surf, light, (x + 10, y0, 12, y1 - y0))
            pygame.draw.rect(surf, dark, (x + PIPE_W - 20, y0, 20, y1 - y0))
            pygame.draw.rect(surf, edge, body, 3)
            cap = pygame.Rect(x - 6, cap_y, PIPE_W + 12, CAP_H)
            pygame.draw.rect(surf, mid, cap, border_radius=6)
            pygame.draw.rect(surf, light, (x + 4, cap_y + 4, 12, CAP_H - 8), border_radius=4)
            pygame.draw.rect(surf, dark, (x + PIPE_W - 16, cap_y + 4, 16, CAP_H - 8), border_radius=4)
            pygame.draw.rect(surf, edge, cap, 3, border_radius=6)

    def hud(self, surf):
        if not self.over:
            ui.draw_text(surf, str(self.score), 96, (255, 255, 255), (W // 2, 70), off=4)
        gfx.hud_stat(surf, 20, 16, "TERBAIK", self.best, self.ACCENT, w=150)
        if self.score >= 7 and self.playing:
            ui.draw_text(surf, "PIPA BERGERAK!", 26, (255, 120, 90), (W - 20, 30), "midright")


def main():
    return run(FlappyGame)


if __name__ == "__main__":
    main()
    pygame.quit()
