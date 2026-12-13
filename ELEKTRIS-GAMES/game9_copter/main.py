"""Game 9: Helikopter Gua - tahan A untuk naik, lepas untuk turun, kumpulkan koin."""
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
COL_W = 16
NCOLS = W // COL_W + 4
HX = 230
GRAV, THRUST, VMAX = 820.0, -1250.0, 430.0


class CopterGame(BaseGame):
    KEY = "copter"
    TITLE = "Helikopter Gua"
    HELP = "Tahan A (atau stick atas): naik     Lepas: turun"
    ACCENT = (255, 190, 0)

    def build(self):
        s = gfx.vgradient(W, H, (30, 26, 52), (12, 12, 26)).copy()
        self.bg = s.convert()
        rnd = random.Random(8)
        self.far = pygame.Surface((W, H), pygame.SRCALPHA)
        for _ in range(26):  # siluet stalaktit/stalagmit jauh
            x, w, h = rnd.randrange(W), rnd.randrange(40, 110), rnd.randrange(60, 200)
            pygame.draw.polygon(self.far, (36, 32, 62, 255), [(x, 0), (x + w, 0), (x + w // 2, h)])
            x = rnd.randrange(W)
            pygame.draw.polygon(self.far, (36, 32, 62, 255), [(x, H), (x + w, H), (x + w // 2, H - h)])
        self.far = self.far.convert_alpha()
        b = pygame.Surface((96, 56), pygame.SRCALPHA)
        pygame.draw.polygon(b, (230, 160, 0), [(10, 18), (0, 8), (6, 6), (34, 20), (34, 30)])
        pygame.draw.ellipse(b, (150, 100, 0), (30, 12, 56, 34))
        pygame.draw.ellipse(b, (255, 195, 20), (30, 10, 56, 34))
        pygame.draw.ellipse(b, (150, 225, 255), (58, 14, 28, 22))
        pygame.draw.ellipse(b, (230, 250, 255), (62, 16, 12, 8))
        pygame.draw.line(b, (200, 200, 215), (40, 48), (84, 48), 3)
        pygame.draw.line(b, (200, 200, 215), (52, 42), (52, 48), 3)
        pygame.draw.line(b, (200, 200, 215), (74, 42), (74, 48), 3)
        pygame.draw.line(b, (210, 210, 225), (58, 10), (58, 4), 3)
        self.heli = b.convert_alpha()

    def on_reset(self):
        if not hasattr(self, "bg"):
            self.build()
        self.y = H / 2.0
        self.vy = 0.0
        self.dist = 0.0
        self.coins = 0
        self.cols = []
        self.c = H / 2.0
        self.cv = 0.0
        for _ in range(NCOLS):
            self.cols.append(self.new_col(easy=True))
        self.off = 0.0
        self.pillars = []
        self.coin_list = []
        self.pillar_t = 3.0
        self.coin_t = 1.0
        self.thrust = False
        self.smoke_t = 0.0

    @property
    def speed(self):
        return 320 + min(self.dist / 60, 180)

    def gap(self, easy=False):
        if easy:
            return 420
        return max(215, 360 - self.dist / 55)

    def new_col(self, easy=False):
        g = self.gap(easy)
        self.cv += random.uniform(-260, 260) * 0.016
        self.cv = gfx.clamp(self.cv, -4.5, 4.5)
        self.c += self.cv
        lo, hi = g / 2 + 34, H - g / 2 - 34
        if self.c < lo or self.c > hi:
            self.cv *= -0.6
            self.c = gfx.clamp(self.c, lo, hi)
        return (self.c - g / 2, self.c + g / 2)

    # ------------------------------------------------------------ logika
    def idle(self, dt):
        if not self.over:
            self.y = H / 2 + math.sin(self.t * 3) * 10
            self.off = (self.off + 120 * dt)
            if self.off >= COL_W:
                self.off -= COL_W

    def step(self, dt, ctl):
        self.thrust = ctl.button(BTN_A) or ctl.axis_y(deadzone=0.5) < -0.5
        self.vy += (THRUST if self.thrust else GRAV) * dt
        self.vy = gfx.clamp(self.vy, -VMAX, VMAX)
        self.y += self.vy * dt
        sp = self.speed
        self.dist += sp * dt
        self.score = int(self.dist / 14) + self.coins * 25

        self.off += sp * dt
        while self.off >= COL_W:
            self.off -= COL_W
            self.cols.pop(0)
            self.cols.append(self.new_col())

        for p in self.pillars:
            p[0] -= sp * dt
        for c in self.coin_list:
            c[0] -= sp * dt
        self.pillars = [p for p in self.pillars if p[0] > -80]
        self.coin_list = [c for c in self.coin_list if c[0] > -40]

        self.pillar_t -= dt
        if self.pillar_t <= 0 and self.dist > 2500:
            self.pillar_t = random.uniform(1.6, 3.0)
            i = NCOLS - 1
            top, bot = self.cols[i]
            h = random.uniform(70, 120)
            y = random.uniform(top + 30, bot - 30 - h)
            self.pillars.append([W + 40.0, y, 46, h])
        self.coin_t -= dt
        if self.coin_t <= 0:
            self.coin_t = random.uniform(0.8, 1.6)
            top, bot = self.cols[NCOLS - 1]
            self.coin_list.append([W + 40.0, random.uniform(top + 40, bot - 40)])

        # tabrakan
        me = pygame.Rect(HX - 30, int(self.y) - 14, 60, 30)
        i0 = int((HX - 34 + self.off) // COL_W)
        i1 = int((HX + 40 + self.off) // COL_W)
        hit = False
        for i in range(max(0, i0), min(NCOLS, i1 + 1)):
            top, bot = self.cols[i]
            if me.top < top or me.bottom > bot:
                hit = True
        for p in self.pillars:
            if me.colliderect(pygame.Rect(int(p[0]), int(p[1]), p[2], int(p[3]))):
                hit = True
        if hit:
            self.fx.burst(HX, self.y, 36, [(255, 190, 0), (255, 120, 40), (255, 255, 255), (90, 90, 100)], speed=380, life=0.9, size=8, gravity=350)
            self.lose("TABRAKAN!", f"Jarak {int(self.dist / 14)} m  -  koin {self.coins}", (255, 190, 0), 0.5)
            return
        for c in self.coin_list[:]:
            if math.hypot(c[0] - HX, c[1] - self.y) < 36:
                self.coin_list.remove(c)
                self.coins += 1
                self.floats.add(c[0], c[1] - 20, "+25", (255, 225, 60), 30)
                self.fx.burst(c[0], c[1], 10, (255, 225, 60), speed=200, life=0.4, size=5, gravity=0)

        self.smoke_t -= dt
        if self.smoke_t <= 0:
            self.smoke_t = 0.05
            self.fx.burst(HX - 52, self.y - 4, 1, (140, 135, 160), speed=50, life=0.6, size=7, gravity=-20, angle=math.pi, spread=0.6)

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        surf.blit(self.bg, (0, 0))
        fo = int(self.dist * 0.1) % W
        surf.blit(self.far, (-fo, 0))
        surf.blit(self.far, (W - fo, 0))

        tp = [(-COL_W - int(self.off), 0)]
        bp = [(-COL_W - int(self.off), H)]
        edge_t, edge_b = [], []
        for i, (top, bot) in enumerate(self.cols):
            x = i * COL_W - int(self.off)
            tp.append((x, top))
            bp.append((x, bot))
            edge_t.append((x, top))
            edge_b.append((x, bot))
        tp += [(W + COL_W * 3, 0)]
        bp += [(W + COL_W * 3, H)]
        pygame.draw.polygon(surf, (62, 56, 86), tp)
        pygame.draw.polygon(surf, (62, 56, 86), bp)
        shade_t = [(x, y - 26) for x, y in edge_t]
        shade_b = [(x, y + 26) for x, y in edge_b]
        pygame.draw.lines(surf, (46, 42, 68), False, shade_t, 26)
        pygame.draw.lines(surf, (46, 42, 68), False, shade_b, 26)
        pygame.draw.lines(surf, (150, 138, 190), False, edge_t, 5)
        pygame.draw.lines(surf, (150, 138, 190), False, edge_b, 5)

        for p in self.pillars:
            r = pygame.Rect(int(p[0]), int(p[1]), p[2], int(p[3]))
            pygame.draw.rect(surf, (40, 36, 60), r.inflate(8, 8), border_radius=10)
            pygame.draw.rect(surf, (96, 88, 128), r, border_radius=8)
            pygame.draw.rect(surf, (140, 130, 176), (r.x + 6, r.y + 6, 8, r.h - 12), border_radius=4)
        for c in self.coin_list:
            w = abs(math.cos(self.t * 5 + c[1] * 0.01))
            gfx.draw_glow(surf, (c[0], c[1]), 36, (255, 215, 60), 0.7)
            pygame.draw.ellipse(surf, (200, 140, 0), (int(c[0] - 13 * w - 2), int(c[1] - 15), int(26 * w + 4), 30))
            pygame.draw.ellipse(surf, (255, 220, 70), (int(c[0] - 12 * w), int(c[1] - 13), max(2, int(24 * w)), 26))

        if not (self.over and self.over_t > 0):
            ang = gfx.clamp(-self.vy * 0.045, -18, 18)
            spr = pygame.transform.rotate(self.heli, ang)
            surf.blit(spr, spr.get_rect(center=(HX, int(self.y))))
            # baling-baling berputar
            bw = int(math.cos(self.t * 38) * 60)
            by = int(self.y) - 26
            pygame.draw.line(surf, (225, 225, 240), (HX + 10 - bw, by), (HX + 10 + bw, by), 4)
            if self.thrust and self.playing:
                gfx.draw_glow(surf, (HX - 30, self.y + 6), 30, (255, 200, 100), 0.5)

    def hud(self, surf):
        gfx.hud_stat(surf, 20, 14, "JARAK", f"{int(self.dist / 14)} m", self.ACCENT, w=190)
        gfx.hud_stat(surf, 230, 14, "KOIN", self.coins, (255, 225, 60), w=130)
        gfx.hud_stat(surf, W - 20, 14, "TERBAIK", self.best, ui.GOLD, anchor="topright", w=190)


def main():
    return run(CopterGame)


if __name__ == "__main__":
    main()
    pygame.quit()
