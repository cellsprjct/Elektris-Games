"""Game 3: Tembak Sasaran - bidik, tembak, kejar combo dalam 30 detik."""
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
ROUND_TIME = 30.0
AIM_SPEED = 720
RED, WHITE_T = (235, 60, 60), (245, 245, 250)


class ShooterGame(BaseGame):
    KEY = "shooter"
    TITLE = "Tembak Sasaran"
    HELP = "Stick: bidik     A: tembak"
    ACCENT = (255, 90, 90)

    def build(self):
        s = gfx.vgradient(W, H, (24, 34, 66), (8, 10, 22)).copy()
        hz = 250
        for i in range(1, 16):  # lantai perspektif
            y = hz + int((i / 15) ** 2 * (H - hz))
            pygame.draw.line(s, (30, 46, 92), (0, y), (W, y), 1)
        for i in range(-14, 15):
            pygame.draw.line(s, (30, 46, 92), (W // 2 + i * 22, hz), (W // 2 + i * 150, H), 1)
        pygame.draw.line(s, (60, 90, 170), (0, hz), (W, hz), 2)
        s.blit(gfx.glow(300, (60, 90, 220), 0.5), (W // 2 - 300, hz - 330))
        self.bg = s.convert()

    def on_reset(self):
        if not hasattr(self, "bg"):
            self.build()
        self.cx, self.cy = W / 2.0, H / 2.0
        self.time = ROUND_TIME
        self.combo = 1
        self.combo_t = 0.0
        self.hits = 0
        self.shots = 0
        self.decals = []
        self.recoil = 0.0
        self.streak = 0
        self.spawn()

    def spawn(self):
        gold = self.hits > 0 and self.hits % 6 == 0
        self.gold = gold
        self.tr0 = 36 if gold else max(46, 66 - self.hits)
        self.life0 = 1.3 if gold else max(1.25, 2.4 - self.hits * 0.04)
        self.life = self.life0
        self.tx = random.uniform(130, W - 130)
        self.ty = random.uniform(150, H - 110)
        sp = 0.0
        if self.hits >= 10:
            sp = random.choice((-1, 1)) * random.uniform(110, 240)
        self.tvx = sp
        self.tvy = random.choice((-1, 1)) * random.uniform(60, 150) if self.hits >= 25 else 0.0
        self.pop = 0.0

    @property
    def tr(self):
        shrink = 0.55 + 0.45 * (self.life / self.life0)
        grow = gfx.ease_out(self.pop / 0.18) if self.pop < 0.18 else 1.0
        return self.tr0 * shrink * grow

    def idle(self, dt):
        self.pop += dt

    def step(self, dt, ctl):
        self.pop += dt
        self.cx = gfx.clamp(self.cx + ctl.axis_x() * AIM_SPEED * dt, 0, W)
        self.cy = gfx.clamp(self.cy + ctl.axis_y() * AIM_SPEED * dt, 0, H)
        self.recoil = max(0.0, self.recoil - dt * 5)
        self.time -= dt
        self.combo_t -= dt
        if self.combo_t <= 0 and self.combo > 1:
            self.combo = 1

        self.tx += self.tvx * dt
        self.ty += self.tvy * dt
        if self.tx < 90 or self.tx > W - 90:
            self.tvx *= -1
            self.tx = gfx.clamp(self.tx, 90, W - 90)
        if self.ty < 140 or self.ty > H - 90:
            self.tvy *= -1
            self.ty = gfx.clamp(self.ty, 140, H - 90)

        self.life -= dt
        if self.life <= 0:  # target kabur
            self.fx.burst(self.tx, self.ty, 8, (130, 130, 150), speed=90, life=0.4, size=5, gravity=0)
            self.combo = 1
            self.streak = 0
            self.spawn()

        for d in self.decals:
            d[2] -= dt
        self.decals = [d for d in self.decals if d[2] > 0]

        if ctl.button_pressed(BTN_A):
            self.fire()

        if self.time <= 0:
            self.time = 0.0
            acc = int(100 * self.hits / self.shots) if self.shots else 0
            self.lose("WAKTU HABIS", f"Tembakan tepat {self.hits}/{self.shots}  -  akurasi {acc}%", (255, 200, 40), 0.0)

    def fire(self):
        self.shots += 1
        self.recoil = 1.0
        d = math.hypot(self.cx - self.tx, self.cy - self.ty)
        tr = self.tr
        if d <= tr:
            ring = 5 if d < tr * 0.25 else 3 if d < tr * 0.6 else 1
            if self.gold:
                ring = 10
            pts = ring * min(self.combo, 5)
            self.score += pts
            self.hits += 1
            self.streak += 1
            label = ("BULLSEYE! +" if ring == 5 else "+") + str(pts)
            self.floats.add(self.tx, self.ty - tr - 18, label, (255, 215, 0) if ring >= 5 else (255, 255, 255), 34)
            self.fx.burst(self.tx, self.ty, 26, [(255, 80, 80), (255, 255, 255), (255, 210, 60)], speed=300, life=0.6, size=6, gravity=250)
            self.fx.burst(self.cx, self.cy, 1, (255, 255, 255), speed=0, life=0.15, size=22, gravity=0)
            self.combo += 1
            self.combo_t = 3.0
            self.shake = 0.12 if ring >= 5 else 0.0
            self.spawn()
        else:
            self.decals.append([self.cx, self.cy, 3.0])
            self.fx.burst(self.cx, self.cy, 7, (255, 210, 80), speed=150, life=0.3, size=4, gravity=100)
            self.combo = 1
            self.streak = 0

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        surf.blit(self.bg, (0, 0))
        for x, y, life in self.decals:
            a = min(1.0, life)
            pygame.draw.circle(surf, gfx.lerp_color((24, 30, 56), (10, 10, 16), a), (int(x), int(y)), 6)
            pygame.draw.circle(surf, gfx.lerp_color((30, 46, 92), (150, 160, 190), a), (int(x), int(y)), 6, 1)

        # target
        tr = int(self.tr)
        tx, ty = int(self.tx), int(self.ty)
        if tr > 4:
            col_a, col_b = ((255, 210, 60), (255, 245, 190)) if self.gold else (RED, WHITE_T)
            gfx.draw_glow(surf, (tx, ty), tr + 40, col_a, 0.7)
            pygame.draw.circle(surf, (0, 0, 0), (tx + 4, ty + 6), tr)
            for i, f in enumerate((1.0, 0.78, 0.56, 0.34, 0.14)):
                pygame.draw.circle(surf, col_a if i % 2 == 0 else col_b, (tx, ty), max(2, int(tr * f)))
            pygame.draw.circle(surf, (40, 20, 20), (tx, ty), tr, 3)
            # cincin waktu
            frac = self.life / self.life0
            pygame.draw.arc(surf, (255, 255, 255), (tx - tr - 10, ty - tr - 10, (tr + 10) * 2, (tr + 10) * 2),
                            math.pi / 2, math.pi / 2 + 6.283 * frac, 4)

        # crosshair
        if self.playing or self.intro > 0:
            k = 1 + 0.35 * self.recoil
            cx, cy = int(self.cx), int(self.cy)
            col = (0, 255, 200)
            pygame.draw.circle(surf, col, (cx, cy), int(20 * k), 2)
            pygame.draw.circle(surf, col, (cx, cy), 2)
            gap, ln = int(8 * k), int(16 * k)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pygame.draw.line(surf, col, (cx + dx * (gap + 8), cy + dy * (gap + 8)),
                                 (cx + dx * (gap + 8 + ln), cy + dy * (gap + 8 + ln)), 3)

    def hud(self, surf):
        gfx.hud_stat(surf, 20, 16, "SKOR", self.score, self.ACCENT, w=190)
        gfx.hud_stat(surf, 20, 88, "TERBAIK", self.best, ui.GOLD, w=190)
        # waktu
        frac = self.time / ROUND_TIME
        low = self.time < 8
        col = (255, 80, 80) if low else (255, 200, 60)
        gfx.draw_bar(surf, (W // 2 - 230, 22, 460, 22), frac, col, border=(120, 130, 170))
        if not low or int(self.t * 4) % 2 == 0:
            ui.draw_text(surf, f"{math.ceil(self.time)} dtk", 34, col, (W // 2, 70))
        if self.combo > 1:
            k = 1 + 0.15 * math.sin(self.t * 12)
            ui.draw_text(surf, f"COMBO x{min(self.combo, 5)}", int(40 * k) // 2 * 2, (255, 215, 0), (W - 150, 50), off=3)
            gfx.draw_bar(surf, (W - 270, 82, 240, 10), self.combo_t / 3.0, (255, 215, 0))


def main():
    return run(ShooterGame)


if __name__ == "__main__":
    main()
    pygame.quit()
