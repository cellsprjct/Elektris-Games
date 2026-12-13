"""Game 2: Balapan Lawan AI - salip mobil lawan, pakai nitro, jangan menabrak."""
import math
import os
import random
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import gfx, ui  # noqa: E402
from common.controller import BTN_A, BTN_B  # noqa: E402
from common.framework import BaseGame, run  # noqa: E402

W, H = ui.GAME_W, ui.GAME_H
ROAD_W = 640
HALF = ROAD_W // 2
LANES = 4
LANE_W = ROAD_W // LANES
CAR_W, CAR_H = 64, 116
PLAYER_Y = H - 170
COLORS = [(235, 70, 70), (255, 160, 40), (170, 90, 255), (70, 210, 120), (240, 220, 70), (240, 120, 190)]

_car_cache = {}


def car_sprite(color, player=False):
    key = (color, player)
    s = _car_cache.get(key)
    if s is not None:
        return s
    s = pygame.Surface((CAR_W, CAR_H), pygame.SRCALPHA)
    dark = gfx.shade(color, 0.6)
    light = gfx.shade(color, 1.25)
    for wx, wy in ((2, 16), (52, 16), (2, 76), (52, 76)):
        pygame.draw.rect(s, (18, 18, 22), (wx, wy, 11, 26), border_radius=4)
    pygame.draw.rect(s, dark, (7, 2, 50, 112), border_radius=18)
    pygame.draw.rect(s, color, (9, 3, 46, 108), border_radius=16)
    pygame.draw.rect(s, light, (15, 8, 34, 26), border_radius=10)
    pygame.draw.rect(s, (24, 40, 70), (14, 36, 36, 22), border_radius=7)
    pygame.draw.rect(s, (120, 170, 220), (17, 39, 14, 6), border_radius=3)
    pygame.draw.rect(s, dark, (14, 58, 36, 20), border_radius=5)
    pygame.draw.rect(s, (24, 40, 70), (16, 80, 32, 14), border_radius=5)
    if player:
        pygame.draw.rect(s, (255, 255, 255), (28, 3, 8, 108))
        pygame.draw.rect(s, (255, 230, 60), (30, 3, 4, 108))
    pygame.draw.rect(s, (255, 245, 170), (12, 3, 11, 7), border_radius=3)
    pygame.draw.rect(s, (255, 245, 170), (41, 3, 11, 7), border_radius=3)
    pygame.draw.rect(s, (255, 40, 40), (12, 106, 11, 6), border_radius=3)
    pygame.draw.rect(s, (255, 40, 40), (41, 106, 11, 6), border_radius=3)
    s = _car_cache[key] = s.convert_alpha()
    return s


class RacingGame(BaseGame):
    KEY = "racing"
    TITLE = "Balapan Lawan AI"
    HELP = "Stick: setir     A: nitro     B: rem"
    ACCENT = (0, 200, 255)

    def build(self):
        rnd = random.Random(11)
        s = pygame.Surface((W, H))
        s.fill((46, 128, 62))
        for _ in range(220):
            x, y = rnd.randrange(W), rnd.randrange(H)
            pygame.draw.circle(s, (54, 140, 70) if rnd.random() < 0.5 else (40, 114, 56), (x, y), rnd.randrange(3, 9))
        trees = []
        for side in (0, 1):
            for _ in range(11):
                x = rnd.randrange(10, 150) if side == 0 else rnd.randrange(W - 150, W - 10)
                trees.append((x, rnd.randrange(H), rnd.randrange(22, 40)))
        for x, y, r in sorted(trees, key=lambda t: t[1]):
            for oy in (-H, 0, H):
                pygame.draw.circle(s, (20, 70, 36), (x + 6, y + oy + 8), r)
                pygame.draw.circle(s, (34, 110, 52), (x, y + oy), r)
                pygame.draw.circle(s, (60, 150, 74), (x - r // 3, y + oy - r // 3), r // 2)
        self.scenery = s.convert()

    def on_reset(self):
        if not hasattr(self, "scenery"):
            self.build()
        self.px = float(W // 2 + LANE_W // 2)
        self.amp = 50.0
        self.cars = []
        self.spawn_t = 0.5
        self.elapsed = 0.0
        self.dist = 0.0
        self.scroll = 0.0
        self.passed = 0
        self.bonus = 0
        self.nitro = 1.0
        self.boost = False
        self.braking = False
        self.v = 380.0
        self.steer = 0.0
        self.smoke_t = 0.0

    # ------------------------------------------------------------ logika
    def base_speed(self):
        return 380 + min(self.elapsed * 5.5, 340)

    def cx(self, s):
        """Titik tengah jalan (px layar) pada jarak dunia s: jalan berkelok-kelok."""
        a = self.amp
        return W / 2 + a * math.sin(s / 900.0) + 0.35 * a * math.sin(s / 370.0 + 1.3)

    def slope(self, s):
        a = self.amp
        return a * math.cos(s / 900.0) / 900.0 + 0.35 * a * math.cos(s / 370.0 + 1.3) / 370.0

    def idle(self, dt):
        if not self.over:
            self.scroll += 260 * dt

    def spawn(self):
        free = [i for i in range(LANES) if not any(
            abs(c["off"] - self.lane_off(i)) < LANE_W * 0.6 and c["y"] < 170 for c in self.cars)]
        random.shuffle(free)
        roll = random.random()
        k = 1 if roll < 0.35 else 2 if (roll < 0.80 or self.elapsed < 20) else 3
        base = self.base_speed()
        for lane in free[:min(k, LANES - 1)]:
            self.cars.append({"off": self.lane_off(lane) + random.uniform(-14, 14), "x": W / 2.0, "y": -CAR_H - 20.0,
                              "s": random.uniform(0.42, 0.78) * base, "color": random.choice(COLORS),
                              "passed": False, "near": False})

    @staticmethod
    def lane_off(i):
        return -HALF + LANE_W * i + LANE_W / 2

    def hit_rect(self, x, y):
        return pygame.Rect(int(x - CAR_W // 2 + 8), int(y + 8), CAR_W - 16, CAR_H - 16)

    def step(self, dt, ctl):
        self.elapsed += dt
        self.amp = min(190.0, 50.0 + self.elapsed * 3.5)
        self.boost = ctl.button(BTN_A) and self.nitro > 0.04
        self.braking = ctl.button(BTN_B) and not self.boost
        if self.boost:
            self.nitro = max(0.0, self.nitro - 0.42 * dt)
        else:
            self.nitro = min(1.0, self.nitro + 0.10 * dt)
        target = self.base_speed() * (1.5 if self.boost else 0.62 if self.braking else 1.0)
        self.v += (target - self.v) * min(1.0, dt * 3.5)
        self.scroll += self.v * dt
        self.dist += self.v * dt

        ax = ctl.axis_x(deadzone=0.12)
        self.steer += (ax - self.steer) * min(1.0, dt * 10)
        self.px = gfx.clamp(self.px + self.steer * 560 * dt, CAR_W // 2 + 4, W - CAR_W // 2 - 4)

        self.spawn_t -= dt
        if self.spawn_t <= 0:
            self.spawn()
            self.spawn_t = max(0.42, 1.05 - self.elapsed * 0.009) * random.uniform(0.85, 1.15)

        me = self.hit_rect(self.px, PLAYER_Y)
        # keluar jalur (menyentuh kerb) = tabrakan
        s0 = self.scroll
        left = max(self.cx(s0) - HALF, self.cx(s0 - CAR_H) - HALF)
        right = min(self.cx(s0) + HALF, self.cx(s0 - CAR_H) + HALF)
        if me.left < left - 4 or me.right > right + 4:
            side = -1 if me.left < left - 4 else 1
            self.fx.burst(self.px + side * 28, PLAYER_Y + 50, 30, [(255, 200, 60), (255, 255, 255), (230, 230, 235)],
                          speed=340, life=0.8, size=6, gravity=200)
            self.lose("KELUAR JALUR!", f"Kamu menyalip {self.passed} mobil", (255, 210, 0), 0.5)
            return
        for c in self.cars:
            c["y"] += (self.v - c["s"]) * dt
            c["x"] = self.cx(self.scroll + PLAYER_Y - c["y"]) + c["off"]
            r = self.hit_rect(c["x"], c["y"])
            if me.colliderect(r):
                self.fx.burst((self.px + c["x"]) / 2, PLAYER_Y + 30, 34, [(255, 200, 60), (255, 120, 40), (255, 255, 255)],
                              speed=380, life=0.8, size=7, gravity=200)
                self.fx.burst(self.px, PLAYER_Y + 40, 14, [(90, 90, 100), (60, 60, 70)], speed=120, life=1.0, size=11, gravity=-60)
                self.lose("TABRAKAN!", f"Kamu menyalip {self.passed} mobil", (255, 210, 0), 0.5)
                break
            if not c["passed"] and c["y"] > PLAYER_Y + CAR_H + 10:
                c["passed"] = True
                self.passed += 1
                self.floats.add(c["x"], PLAYER_Y + CAR_H + 10, "+10", (255, 255, 255), 28)
            if (not c["near"] and PLAYER_Y - 30 < c["y"] < PLAYER_Y + CAR_H and abs(c["x"] - self.px) < CAR_W + 16):
                c["near"] = True
                self.bonus += 5
                self.floats.add(self.px, PLAYER_Y - 30, "NYARIS! +5", (0, 255, 200), 26)
        self.cars = [c for c in self.cars if -400 < c["y"] < H + 160]
        self.score = int(self.dist / 120) + self.passed * 10 + self.bonus

        self.smoke_t -= dt
        if self.smoke_t <= 0:
            self.smoke_t = 0.03
            if self.boost:
                self.fx.burst(self.px - 14, PLAYER_Y + CAR_H, 1, [(255, 200, 60), (255, 120, 30)], speed=170, life=0.3,
                              size=8, gravity=0, angle=math.pi / 2, spread=0.4)
                self.fx.burst(self.px + 14, PLAYER_Y + CAR_H, 1, [(255, 200, 60), (255, 120, 30)], speed=170, life=0.3,
                              size=8, gravity=0, angle=math.pi / 2, spread=0.4)
            else:
                self.fx.burst(self.px, PLAYER_Y + CAR_H, 1, (150, 150, 165), speed=40, life=0.45, size=5, gravity=0,
                              angle=math.pi / 2, spread=0.5)

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        off = int(self.scroll * 0.9) % H
        surf.blit(self.scenery, (0, off))
        surf.blit(self.scenery, (0, off - H))
        self.draw_road(surf)

        # garis kecepatan saat nitro
        if self.boost and self.playing:
            for i in range(14):
                x = int(self.cx(self.scroll)) - HALF + 20 + (i * 53 + int(self.t * 900) * (i % 3 + 1)) % (ROAD_W - 40)
                y = (int(self.t * 2200) * (i % 4 + 1) + i * 97) % H
                pygame.draw.line(surf, (200, 230, 255), (x, y), (x, y + 70), 2)

        for c in sorted(self.cars, key=lambda c: c["y"]):
            spr_c = car_sprite(c["color"])
            ang_c = -math.degrees(math.atan(self.slope(self.scroll + PLAYER_Y - c["y"] - CAR_H / 2)))
            if abs(ang_c) > 2.0:
                spr_c = pygame.transform.rotate(spr_c, ang_c)
            surf.blit(spr_c, spr_c.get_rect(center=(int(c["x"]), int(c["y"]) + CAR_H // 2)))

        spr = car_sprite((0, 150, 235), True)
        ang = -self.steer * 9
        if abs(ang) > 0.5:
            spr = pygame.transform.rotate(spr, ang)
        if self.boost:
            gfx.draw_glow(surf, (self.px, PLAYER_Y + CAR_H), 70, (255, 160, 40), 0.9)
        if not self.over:
            surf.blit(spr, spr.get_rect(center=(int(self.px), PLAYER_Y + CAR_H // 2)))

    def draw_road(self, surf):
        def P(s, dx):  # s = jarak dunia; y layar = PLAYER_Y + scroll - s
            return (int(self.cx(s) + dx), int(PLAYER_Y + self.scroll - s))

        lo, hi = self.scroll + PLAYER_Y - H - 40, self.scroll + PLAYER_Y + 40
        n = 46
        ss = [lo + (hi - lo) * i / n for i in range(n + 1)]
        # aspal
        pts = [P(s, -HALF) for s in ss] + [P(s, HALF) for s in reversed(ss)]
        pygame.draw.polygon(surf, (58, 62, 72), pts)
        # kerb: belang merah-putih mengikuti kelokan
        k0, k1 = int(lo // 40), int(hi // 40) + 1
        for k in range(k0, k1):
            a, b = k * 40, k * 40 + 40
            col = (220, 50, 50) if k % 2 == 0 else (232, 232, 238)
            for dx0, dx1 in ((-HALF - 14, -HALF), (HALF, HALF + 14)):
                pygame.draw.polygon(surf, col, [P(a, dx0), P(b, dx0), P(b, dx1), P(a, dx1)])
        # garis tepi putih
        pygame.draw.lines(surf, (240, 240, 245), False, [P(s, -HALF + 5) for s in ss], 3)
        pygame.draw.lines(surf, (240, 240, 245), False, [P(s, HALF - 5) for s in ss], 3)
        # marka putus-putus antar lajur
        d0, d1 = int(lo // 100), int(hi // 100) + 1
        for k in range(d0, d1):
            a, b = k * 100, k * 100 + 56
            for i in range(1, LANES):
                dx = -HALF + LANE_W * i
                m = (a + b) / 2
                pygame.draw.polygon(surf, (225, 225, 230), [P(a, dx - 3), P(m, dx - 3), P(b, dx - 3), P(b, dx + 3),
                                                            P(m, dx + 3), P(a, dx + 3)])

    def hud(self, surf):
        gfx.hud_stat(surf, 20, 16, "SKOR", self.score, self.ACCENT, w=190)
        gfx.hud_stat(surf, 20, 88, "MENYALIP", self.passed, (255, 255, 255), w=190)
        gfx.hud_stat(surf, W - 20, 16, "KM/JAM", int(self.v * 0.32), (255, 200, 60), anchor="topright", w=190)
        # bar nitro
        ui.draw_text(surf, "NITRO (A)", 18, ui.DIM, (W - 210, H - 74), "midleft", shadow=None)
        gfx.draw_bar(surf, (W - 210, H - 56, 190, 18), self.nitro, (255, 170, 40) if self.nitro > 0.2 else (255, 80, 60),
                     border=(120, 130, 170))
        if self.braking:
            ui.draw_text(surf, "REM", 26, (255, 90, 90), (W // 2, H - 30))
        if self.boost:
            ui.draw_text(surf, "NITRO!", 30, (255, 200, 60), (W // 2, H - 30))


def main():
    return run(RacingGame)


if __name__ == "__main__":
    main()
    pygame.quit()