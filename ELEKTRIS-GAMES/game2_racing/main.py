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
ROAD_W = 720
ROAD_L = (W - ROAD_W) // 2
ROAD_R = ROAD_L + ROAD_W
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
                x = rnd.randrange(10, ROAD_L - 50) if side == 0 else rnd.randrange(ROAD_R + 50, W - 10)
                trees.append((x, rnd.randrange(H), rnd.randrange(22, 40)))
        for x, y, r in sorted(trees, key=lambda t: t[1]):
            for oy in (-H, 0, H):
                pygame.draw.circle(s, (20, 70, 36), (x + 6, y + oy + 8), r)
                pygame.draw.circle(s, (34, 110, 52), (x, y + oy), r)
                pygame.draw.circle(s, (60, 150, 74), (x - r // 3, y + oy - r // 3), r // 2)
        self.scenery = s.convert()
        r = pygame.Surface((ROAD_W, H))
        r.fill((58, 62, 72))
        rnd = random.Random(3)
        for _ in range(500):
            pygame.draw.circle(r, (64, 68, 80) if rnd.random() < 0.5 else (52, 56, 66),
                               (rnd.randrange(ROAD_W), rnd.randrange(H)), 2)
        self.road = r.convert()

    def on_reset(self):
        if not hasattr(self, "scenery"):
            self.build()
        self.px = float(W // 2 + LANE_W // 2)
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

    def idle(self, dt):
        if not self.over:
            self.scroll += 260 * dt

    def spawn(self):
        free = [i for i in range(LANES) if not any(
            abs(c["x"] - self.lane_x(i)) < LANE_W * 0.6 and c["y"] < 160 for c in self.cars)]
        random.shuffle(free)
        roll = random.random()
        k = 1 if roll < 0.6 else 2 if (roll < 0.95 or self.elapsed < 40) else 3
        base = self.base_speed()
        for lane in free[:min(k, LANES - 1)]:
            self.cars.append({"x": self.lane_x(lane) + random.uniform(-26, 26), "y": -CAR_H - 20.0,
                              "s": random.uniform(0.42, 0.78) * base, "color": random.choice(COLORS),
                              "passed": False, "near": False})

    @staticmethod
    def lane_x(i):
        return ROAD_L + LANE_W * i + LANE_W / 2

    def hit_rect(self, x, y):
        return pygame.Rect(int(x - CAR_W // 2 + 8), int(y + 8), CAR_W - 16, CAR_H - 16)

    def step(self, dt, ctl):
        self.elapsed += dt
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
        self.px = gfx.clamp(self.px + self.steer * 560 * dt, ROAD_L + CAR_W // 2 + 6, ROAD_R - CAR_W // 2 - 6)

        self.spawn_t -= dt
        if self.spawn_t <= 0:
            self.spawn()
            self.spawn_t = max(0.42, 1.05 - self.elapsed * 0.009) * random.uniform(0.85, 1.15)

        me = self.hit_rect(self.px, PLAYER_Y)
        for c in self.cars:
            c["y"] += (self.v - c["s"]) * dt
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
        surf.blit(self.road, (ROAD_L, 0))

        # kerb merah-putih
        koff = int(self.scroll) % 80
        for y in range(-80, H + 80, 80):
            for x in (ROAD_L - 14, ROAD_R):
                pygame.draw.rect(surf, (230, 230, 235), (x, y + koff, 14, 40))
                pygame.draw.rect(surf, (220, 50, 50), (x, y + koff + 40, 14, 40))
        pygame.draw.line(surf, (240, 240, 245), (ROAD_L + 4, 0), (ROAD_L + 4, H), 3)
        pygame.draw.line(surf, (240, 240, 245), (ROAD_R - 4, 0), (ROAD_R - 4, H), 3)
        doff = int(self.scroll) % 100
        for i in range(1, LANES):
            x = ROAD_L + LANE_W * i
            for y in range(-100, H + 100, 100):
                pygame.draw.rect(surf, (225, 225, 230), (x - 3, y + doff, 6, 56))

        # garis kecepatan saat nitro
        if self.boost and self.playing:
            for i in range(14):
                x = ROAD_L + 20 + (i * 53 + int(self.t * 900) * (i % 3 + 1)) % (ROAD_W - 40)
                y = (int(self.t * 2200) * (i % 4 + 1) + i * 97) % H
                pygame.draw.line(surf, (200, 230, 255), (x, y), (x, y + 70), 2)

        for c in sorted(self.cars, key=lambda c: c["y"]):
            surf.blit(car_sprite(c["color"]), (int(c["x"]) - CAR_W // 2, int(c["y"])))

        spr = car_sprite((0, 150, 235), True)
        ang = -self.steer * 9
        if abs(ang) > 0.5:
            spr = pygame.transform.rotate(spr, ang)
        if self.boost:
            gfx.draw_glow(surf, (self.px, PLAYER_Y + CAR_H), 70, (255, 160, 40), 0.9)
        if not self.over:
            surf.blit(spr, spr.get_rect(center=(int(self.px), PLAYER_Y + CAR_H // 2)))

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
