"""Game 10: Pertarungan Tank - bertahan dari gelombang tank musuh di arena."""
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
TR = 22  # radius tank
MAX_AMMO = 8
WALLS = [(300, 130, 40, 150), (940, 350, 40, 150), (560, 270, 160, 40), (150, 430, 160, 40),
         (970, 160, 160, 40), (610, 80, 60, 60), (610, 490, 60, 60)]
KINDS = {  # warna, hp, kecepatan, jeda tembak
    0: ((200, 60, 60), 1, 78, 2.4),
    1: ((150, 70, 200), 3, 52, 1.9),
    2: ((230, 150, 40), 1, 125, 3.0),
}
_spr_cache = {}


def tank_surface(color):
    s = pygame.Surface((72, 56), pygame.SRCALPHA)
    pygame.draw.rect(s, (24, 28, 24), (8, 6, 44, 12), border_radius=4)
    pygame.draw.rect(s, (24, 28, 24), (8, 38, 44, 12), border_radius=4)
    pygame.draw.rect(s, gfx.shade(color, 0.6), (10, 11, 40, 34), border_radius=7)
    pygame.draw.rect(s, color, (12, 13, 36, 30), border_radius=6)
    pygame.draw.rect(s, (50, 56, 50), (30, 24, 40, 8), border_radius=3)
    pygame.draw.rect(s, (90, 96, 90), (30, 25, 40, 3), border_radius=2)
    pygame.draw.circle(s, gfx.shade(color, 0.7), (28, 28), 13)
    pygame.draw.circle(s, gfx.shade(color, 1.25), (28, 28), 10)
    pygame.draw.circle(s, gfx.shade(color, 0.7), (26, 26), 3)
    return s.convert_alpha()


def rotated(color, ang):
    step = int(round(math.degrees(ang) / 6.0)) % 60
    key = (color, step)
    spr = _spr_cache.get(key)
    if spr is None:
        base = _spr_cache.get((color, "base"))
        if base is None:
            base = _spr_cache[(color, "base")] = tank_surface(color)
        spr = _spr_cache[key] = pygame.transform.rotate(base, -step * 6.0)
    return spr


def push_out(x, y, r, rect):
    qx, qy = gfx.closest_on_rect(x, y, rect)
    dx, dy = x - qx, y - qy
    d = math.hypot(dx, dy)
    if d >= r:
        return x, y, False
    if d < 0.001:
        return x, y - r, True
    return qx + dx / d * r, qy + dy / d * r, True


class TankGame(BaseGame):
    KEY = "tank"
    TITLE = "Pertarungan Tank"
    HELP = "Stick: jalan & arahkan     A: tembak"
    ACCENT = (130, 210, 100)

    def build(self):
        rnd = random.Random(2)
        s = pygame.Surface((W, H))
        s.fill((74, 104, 62))
        for _ in range(260):
            pygame.draw.circle(s, rnd.choice(((68, 98, 56), (82, 112, 68), (90, 112, 70))), (rnd.randrange(W), rnd.randrange(H)), rnd.randrange(6, 26))
        for x in range(0, W, 80):
            pygame.draw.line(s, (66, 94, 56), (x, 0), (x, H))
        for y in range(0, H, 80):
            pygame.draw.line(s, (66, 94, 56), (0, y), (W, y))
        pygame.draw.rect(s, (40, 56, 36), (0, 0, W, H), 8)
        self.bg = s.convert()
        self.walls = [pygame.Rect(*w) for w in WALLS]

    def on_reset(self):
        if not hasattr(self, "bg"):
            self.build()
        self.px, self.py = W / 2.0, H / 2.0
        self.ang = 0.0
        self.hp = 3
        self.inv = 0.0
        self.ammo = MAX_AMMO
        self.ammo_t = 0.0
        self.cd = 0.0
        self.bullets = []
        self.enemies = []
        self.wave = 0
        self.next_wave = 0.3
        self.moving = False

    # ------------------------------------------------------------ logika
    def spawn_wave(self):
        self.wave += 1
        n = min(9, 2 + self.wave)
        for i in range(n):
            kind = 0
            if self.wave >= 2 and random.random() < 0.3:
                kind = 2
            if self.wave >= 3 and random.random() < 0.28:
                kind = 1
            for _ in range(40):
                x, y = random.choice((random.uniform(40, W - 40), random.choice((40, W - 40)))), random.uniform(40, H - 40)
                if random.random() < 0.5:
                    x, y = random.choice((40, W - 40)), random.uniform(40, H - 40)
                else:
                    x, y = random.uniform(40, W - 40), random.choice((40, H - 40))
                if math.hypot(x - self.px, y - self.py) > 380 and not any(w.inflate(60, 60).collidepoint(x, y) for w in self.walls):
                    break
            col, hp, sp, cd = KINDS[kind]
            self.enemies.append({"x": x, "y": y, "a": 0.0, "hp": hp, "kind": kind, "cd": random.uniform(1.0, cd + 1.0), "flash": 0.0})
        self.floats.add(W // 2, H // 2 - 60, f"GELOMBANG {self.wave}", (255, 255, 255), 56, 1.5)

    def move_tank(self, x, y):
        for w in self.walls:
            x, y, _ = push_out(x, y, TR, w)
        return gfx.clamp(x, TR + 8, W - TR - 8), gfx.clamp(y, TR + 8, H - TR - 8)

    def shoot(self, x, y, a, own, speed):
        self.bullets.append({"x": x + math.cos(a) * 38, "y": y + math.sin(a) * 38, "vx": math.cos(a) * speed,
                             "vy": math.sin(a) * speed, "own": own, "life": 2.5})
        self.fx.burst(x + math.cos(a) * 40, y + math.sin(a) * 40, 6, [(255, 230, 120), (255, 255, 255)], speed=160, life=0.2, size=5, gravity=0, angle=a, spread=0.6)

    def step(self, dt, ctl):
        ax, ay = ctl.axis_x(), ctl.axis_y()
        mag = min(1.0, math.hypot(ax, ay))
        self.moving = mag > 0.1
        if self.moving:
            target = math.atan2(ay, ax)
            d = (target - self.ang + math.pi) % (2 * math.pi) - math.pi
            self.ang += gfx.clamp(d, -9 * dt, 9 * dt)
            spd = 210 * mag * (1.0 if abs(d) < 1.2 else 0.35)
            self.px += math.cos(self.ang) * spd * dt
            self.py += math.sin(self.ang) * spd * dt
            self.px, self.py = self.move_tank(self.px, self.py)
            if random.random() < 0.3:
                self.fx.burst(self.px - math.cos(self.ang) * 26, self.py - math.sin(self.ang) * 26, 1, (120, 100, 70), speed=30, life=0.5, size=5, gravity=0)

        self.inv = max(0.0, self.inv - dt)
        self.cd -= dt
        if self.ammo < MAX_AMMO:
            self.ammo_t += dt
            if self.ammo_t >= 0.85:
                self.ammo_t = 0.0
                self.ammo += 1
        if ctl.button_pressed(BTN_A) and self.cd <= 0 and self.ammo > 0:
            self.cd = 0.26
            self.ammo -= 1
            self.shoot(self.px, self.py, self.ang, "p", 640)

        # musuh
        for e in self.enemies:
            col, hp, sp, cdmax = KINDS[e["kind"]]
            e["flash"] = max(0.0, e["flash"] - dt)
            want = math.atan2(self.py - e["y"], self.px - e["x"])
            d = (want - e["a"] + math.pi) % (2 * math.pi) - math.pi
            e["a"] += gfx.clamp(d, -3.0 * dt, 3.0 * dt)
            dist = math.hypot(self.px - e["x"], self.py - e["y"])
            go = dist > (230 if e["kind"] != 2 else 120)
            if go:
                e["x"] += math.cos(e["a"]) * sp * dt
                e["y"] += math.sin(e["a"]) * sp * dt
            e["x"], e["y"] = self.move_tank(e["x"], e["y"])
            for o in self.enemies:
                if o is not e:
                    dx, dy = e["x"] - o["x"], e["y"] - o["y"]
                    dd = math.hypot(dx, dy)
                    if 0.01 < dd < TR * 2:
                        e["x"] += dx / dd * (TR * 2 - dd) * 0.5
                        e["y"] += dy / dd * (TR * 2 - dd) * 0.5
            e["cd"] -= dt
            if e["cd"] <= 0 and abs(d) < 0.5:
                e["cd"] = cdmax * random.uniform(0.85, 1.2)
                err = random.uniform(-0.12, 0.12) * (2.2 if e["kind"] == 2 else 1.0)
                self.shoot(e["x"], e["y"], e["a"] + err, "e", 330)

        # peluru
        for b in self.bullets[:]:
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            b["life"] -= dt
            dead = b["life"] <= 0 or not (6 < b["x"] < W - 6 and 6 < b["y"] < H - 6)
            if not dead and any(w.collidepoint(b["x"], b["y"]) for w in self.walls):
                dead = True
                self.fx.burst(b["x"], b["y"], 5, [(200, 200, 210), (255, 220, 120)], speed=150, life=0.3, size=4, gravity=0)
            if not dead and b["own"] == "p":
                for e in self.enemies[:]:
                    if math.hypot(b["x"] - e["x"], b["y"] - e["y"]) < TR + 4:
                        dead = True
                        e["hp"] -= 1
                        e["flash"] = 0.15
                        if e["hp"] <= 0:
                            self.enemies.remove(e)
                            pts = {0: 50, 1: 150, 2: 75}[e["kind"]]
                            self.score += pts
                            self.floats.add(e["x"], e["y"] - 30, f"+{pts}", (255, 230, 100), 30)
                            self.fx.burst(e["x"], e["y"], 30, [(255, 200, 60), (255, 110, 40), (80, 80, 80)], speed=320, life=0.8, size=8, gravity=100)
                            self.ammo = min(MAX_AMMO, self.ammo + 1)
                            self.shake = max(self.shake, 0.15)
                        else:
                            self.fx.burst(b["x"], b["y"], 8, (255, 220, 120), speed=180, life=0.3, size=4, gravity=0)
                        break
            elif not dead and b["own"] == "e" and self.inv <= 0:
                if math.hypot(b["x"] - self.px, b["y"] - self.py) < TR:
                    dead = True
                    self.hit_player()
            if dead:
                self.bullets.remove(b)

        if not self.enemies and not self.over:
            self.next_wave -= dt
            if self.next_wave <= 0:
                if self.wave > 0:
                    self.score += 100 * self.wave
                    self.ammo = MAX_AMMO
                    if self.wave % 2 == 0:
                        self.hp = min(3, self.hp + 1)
                self.spawn_wave()
                self.next_wave = 1.6

    def hit_player(self):
        self.hp -= 1
        self.inv = 1.3
        self.shake = 0.3
        self.fx.burst(self.px, self.py, 22, [(255, 120, 60), (255, 220, 100)], speed=280, life=0.6, size=7, gravity=60)
        if self.hp <= 0:
            self.fx.burst(self.px, self.py, 40, [(255, 200, 60), (255, 110, 40), (90, 90, 90)], speed=380, life=1.0, size=9, gravity=100)
            self.lose("TANK HANCUR", f"Kamu bertahan sampai gelombang {self.wave}", shake=0.5)

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        surf.blit(self.bg, (0, 0))
        for w in self.walls:
            pygame.draw.rect(surf, (36, 44, 36), w.move(5, 6), border_radius=5)
            pygame.draw.rect(surf, (96, 100, 112), w, border_radius=5)
            pygame.draw.rect(surf, (140, 146, 162), w.inflate(-8, -8), 3, border_radius=3)
            pygame.draw.line(surf, (70, 74, 86), w.topleft, w.bottomright, 2)

        for e in self.enemies:
            col = KINDS[e["kind"]][0]
            spr = rotated((255, 255, 255) if e["flash"] > 0 else col, e["a"])
            surf.blit(spr, spr.get_rect(center=(int(e["x"]), int(e["y"]))))
            if e["kind"] == 1:
                gfx.draw_bar(surf, (int(e["x"]) - 22, int(e["y"]) - 36, 44, 6), e["hp"] / 3.0, (255, 90, 90), bg=(30, 20, 20))

        if not (self.over and self.over_t > 0):
            blink = self.inv > 0 and int(self.t * 14) % 2 == 0
            if not blink:
                spr = rotated((60, 150, 230), self.ang)
                surf.blit(spr, spr.get_rect(center=(int(self.px), int(self.py))))

        for b in self.bullets:
            c = (255, 235, 120) if b["own"] == "p" else (255, 90, 80)
            gfx.draw_glow(surf, (b["x"], b["y"]), 18, c, 0.8)
            pygame.draw.circle(surf, c, (int(b["x"]), int(b["y"])), 5)
            pygame.draw.circle(surf, (255, 255, 255), (int(b["x"]), int(b["y"])), 2)

    def hud(self, surf):
        gfx.hud_stat(surf, 20, 14, "SKOR", self.score, self.ACCENT, w=190)
        gfx.hud_stat(surf, 230, 14, "GELOMBANG", self.wave, (255, 255, 255), w=170)
        gfx.hud_stat(surf, W - 20, 14, "TERBAIK", self.best, ui.GOLD, anchor="topright", w=190)
        for i in range(3):
            x = W // 2 - 50 + i * 50
            col = (255, 90, 110) if i < self.hp else (60, 40, 56)
            pygame.draw.circle(surf, col, (x - 7, 30), 11)
            pygame.draw.circle(surf, col, (x + 7, 30), 11)
            pygame.draw.polygon(surf, col, [(x - 17, 34), (x + 17, 34), (x, 52)])
        for i in range(MAX_AMMO):
            r = pygame.Rect(20 + i * 24, H - 38, 16, 24)
            col = (255, 220, 90) if i < self.ammo else (50, 56, 70)
            pygame.draw.rect(surf, col, r, border_radius=5)
            pygame.draw.rect(surf, (255, 255, 255) if i < self.ammo else (80, 86, 100), r, 2, border_radius=5)


def main():
    return run(TankGame)


if __name__ == "__main__":
    main()
    pygame.quit()
