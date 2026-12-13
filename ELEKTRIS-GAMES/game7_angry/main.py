"""Game 7: Angry Birds 2D - tarik ketapel dengan stick, tekan A untuk melepas, hancurkan semua babi."""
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
GROUND_Y = H - 70
SLING = (190, GROUND_Y - 112)       # titik ketapel (tempat burung)
MAX_PULL = 120.0
LAUNCH_K = 8.4
GRAVITY = 900.0
BIRD_R = 17
BIRDS_PER_LEVEL = 5
POST_W, POST_H, PLANK_H = 22, 90, 20
PIG = 44


def make_level(n):
    items = []

    def pig(x, y):
        items.append({"k": "pig", "x": float(x), "y": float(y), "w": PIG, "h": PIG, "hp": 40.0, "mhp": 40.0, "vy": 0.0})

    def wood(x, y, w, h):
        items.append({"k": "wood", "x": float(x), "y": float(y), "w": w, "h": h, "hp": 70.0, "mhp": 70.0, "vy": 0.0})

    def tower(x, floors, pig_inside=False, pig_top=True):
        base = GROUND_Y
        for f in range(floors):
            top = base - POST_H
            wood(x, top, POST_W, POST_H)
            wood(x + 100, top, POST_W, POST_H)
            if f == 0 and pig_inside:
                pig(x + 39, base - PIG)
            wood(x - 10, top - PLANK_H, 142, PLANK_H)
            base = top - PLANK_H
        if pig_top:
            pig(x + 39, base - PIG)

    if n == 0:
        tower(820, 1)
        pig(1080, GROUND_Y - PIG)
    elif n == 1:
        tower(760, 2, pig_inside=True, pig_top=False)
        tower(1020, 1)
    else:
        tower(720, 2, pig_inside=True)
        tower(930, 3, pig_top=True)
        pig(1170, GROUND_Y - PIG)
        wood(1140, GROUND_Y - 80, POST_W, 80)
    return items


class AngryGame(BaseGame):
    KEY = "angry"
    TITLE = "Angry Birds 2D"
    HELP = "Stick: tarik ketapel     A: lepaskan"
    ACCENT = (240, 80, 70)
    INTRO = 1.5

    def build(self):
        self.sky = gfx.vgradient(W, GROUND_Y, (92, 176, 255), (200, 236, 255))
        rnd = random.Random(4)
        self.hills = []
        for col, base, amp in (((150, 205, 190), 150, 46), ((96, 176, 112), 90, 34)):
            s = pygame.Surface((W, 200), pygame.SRCALPHA)
            p1, p2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
            pts = [(0, 200)]
            for x in range(0, W + 1, 20):
                pts.append((x, 200 - base - amp * math.sin(x / W * 12.5 + p1) - amp * 0.5 * math.sin(x / W * 31 + p2)))
            pts.append((W, 200))
            pygame.draw.polygon(s, col, pts)
            self.hills.append(s.convert_alpha())
        self.cloud = pygame.Surface((190, 90), pygame.SRCALPHA)
        for dx, dy, r in ((50, 52, 34), (95, 38, 44), (140, 56, 32), (100, 62, 34), (70, 62, 30)):
            pygame.draw.circle(self.cloud, (255, 255, 255, 235), (dx, dy), r)
        self.cloud = self.cloud.convert_alpha()
        self.clouds = [[rnd.uniform(0, W), rnd.uniform(30, 220)] for _ in range(5)]
        g = pygame.Surface((W, H - GROUND_Y))
        g.fill((120, 84, 50))
        pygame.draw.rect(g, (92, 190, 70), (0, 0, W, 16))
        pygame.draw.rect(g, (140, 230, 100), (0, 0, W, 5))
        for x in range(0, W, 38):
            pygame.draw.circle(g, (104, 72, 44), (x + 10, 40 + (x * 7) % 18), 5)
        self.ground = g.convert()
        # sprite
        b = pygame.Surface((46, 46), pygame.SRCALPHA)
        pygame.draw.circle(b, (120, 20, 20), (23, 23), 22)
        pygame.draw.circle(b, (232, 52, 52), (23, 23), 20)
        pygame.draw.ellipse(b, (250, 220, 200), (10, 24, 26, 18))
        pygame.draw.circle(b, (255, 255, 255), (29, 17), 7)
        pygame.draw.circle(b, (255, 255, 255), (17, 17), 7)
        pygame.draw.circle(b, (20, 20, 30), (31, 18), 3)
        pygame.draw.circle(b, (20, 20, 30), (19, 18), 3)
        pygame.draw.line(b, (40, 10, 10), (11, 9), (24, 14), 4)
        pygame.draw.line(b, (40, 10, 10), (35, 9), (24, 14), 4)
        pygame.draw.polygon(b, (255, 200, 40), [(24, 21), (38, 25), (24, 30)])
        pygame.draw.polygon(b, (200, 30, 30), [(18, 4), (23, -2), (28, 4)])
        self.bird_img = b.convert_alpha()
        # babi
        pg = []
        for hurt in (0, 1):
            s = pygame.Surface((PIG, PIG), pygame.SRCALPHA)
            body = (120, 205, 90) if not hurt else (150, 190, 110)
            pygame.draw.circle(s, (40, 100, 30), (22, 22), 22)
            pygame.draw.circle(s, body, (22, 22), 20)
            pygame.draw.circle(s, body, (7, 6), 6)
            pygame.draw.circle(s, body, (37, 6), 6)
            pygame.draw.ellipse(s, (150, 230, 120), (12, 20, 20, 15))
            pygame.draw.circle(s, (50, 120, 40), (18, 27), 2)
            pygame.draw.circle(s, (50, 120, 40), (26, 27), 2)
            for ex in (14, 30):
                pygame.draw.circle(s, (255, 255, 255), (ex, 15), 6)
                pygame.draw.circle(s, (20, 30, 20), (ex + (1 if not hurt else 0), 16), 2)
            if hurt:
                pygame.draw.line(s, (90, 50, 40), (8, 8), (18, 12), 3)
                pygame.draw.line(s, (90, 50, 40), (30, 30), (38, 36), 3)
            pg.append(s.convert_alpha())
        self.pigs = pg

    # ------------------------------------------------------------ state
    def on_reset(self):
        if not hasattr(self, "sky"):
            self.build()
        self.level = 0
        self.start_level()

    def start_level(self):
        self.items = make_level(self.level)
        self.birds_left = BIRDS_PER_LEVEL
        self.wind = random.uniform(-70, 70)
        self.phase = "aim"
        self.pull = [0.0, 0.0]
        self.bird = {"x": SLING[0], "y": SLING[1], "vx": 0.0, "vy": 0.0}
        self.fly_t = 0.0
        self.rest_t = 0.0
        self.settle = 0.0
        self.cleared = 0.0

    # ------------------------------------------------------------ logika
    def pull_vec(self, ctl):
        ax, ay = ctl.axis_x(deadzone=0.1), ctl.axis_y(deadzone=0.1)
        ln = math.hypot(ax, ay)
        if ln > 1:
            ax, ay = ax / ln, ay / ln
        dx, dy = min(0.0, ax) * MAX_PULL, max(-0.3, ay) * MAX_PULL
        return dx, dy

    def launch_vel(self, dx, dy):
        return -dx * LAUNCH_K, -dy * LAUNCH_K

    def idle(self, dt):
        for c in self.clouds:
            c[0] = (c[0] + self.wind * 0.25 * dt) % (W + 200)

    def step(self, dt, ctl):
        for c in self.clouds:
            c[0] = (c[0] + self.wind * 0.25 * dt) % (W + 200)

        self.update_items(dt)

        if self.cleared > 0:
            self.cleared -= dt
            if self.cleared <= 0:
                self.level += 1
                if self.level >= 3:
                    self.score += 0
                    self.win("SEMUA BABI HANCUR!", "Kamu menyelesaikan semua level")
                else:
                    self.start_level()
                    self.floats.add(W // 2, H // 2 - 40, f"LEVEL {self.level + 1}", (255, 255, 255), 64, 1.4)
            return

        alive = [i for i in self.items if i["k"] == "pig"]
        if not alive and self.phase != "done":
            self.phase = "done"
            bonus = self.birds_left * 500
            self.score += bonus
            self.floats.add(W // 2, H // 2 - 40, f"LEVEL SELESAI!  +{bonus}", (255, 225, 60), 50, 1.8)
            self.cleared = 2.0
            return

        if self.phase == "aim":
            dx, dy = self.pull_vec(ctl)
            self.pull = [self.pull[0] + (dx - self.pull[0]) * min(1, dt * 22), self.pull[1] + (dy - self.pull[1]) * min(1, dt * 22)]
            self.bird["x"], self.bird["y"] = SLING[0] + self.pull[0], SLING[1] + self.pull[1]
            if ctl.button_pressed(BTN_A) and math.hypot(*self.pull) > 28:
                vx, vy = self.launch_vel(*self.pull)
                self.bird.update(vx=vx, vy=vy)
                self.phase = "fly"
                self.birds_left -= 1
                self.fly_t = 0.0
                self.rest_t = 0.0
                self.fx.burst(SLING[0], SLING[1], 10, (255, 255, 255), speed=140, life=0.3, size=4, gravity=0)
        elif self.phase == "fly":
            self.fly_t += dt
            for _ in range(3):
                self.fly_step(dt / 3)
                if self.phase != "fly":
                    break
        elif self.phase == "settle":
            self.settle -= dt
            if self.settle <= 0:
                if self.birds_left <= 0:
                    self.phase = "done"
                    self.lose("BURUNG HABIS", f"Level {self.level + 1}: masih ada babi tersisa")
                else:
                    self.phase = "aim"
                    self.pull = [0.0, 0.0]
                    self.bird = {"x": SLING[0], "y": SLING[1], "vx": 0.0, "vy": 0.0}

    def fly_step(self, dt):
        b = self.bird
        b["vy"] += GRAVITY * dt
        b["vx"] += self.wind * dt
        b["x"] += b["vx"] * dt
        b["y"] += b["vy"] * dt
        # tanah
        if b["y"] + BIRD_R >= GROUND_Y:
            b["y"] = GROUND_Y - BIRD_R
            if abs(b["vy"]) > 140:
                self.fx.burst(b["x"], GROUND_Y, 8, [(150, 110, 70), (110, 80, 50)], speed=140, life=0.4, size=5, gravity=300, angle=-math.pi / 2, spread=1.8)
            b["vy"] = -b["vy"] * 0.3 if abs(b["vy"]) > 140 else 0.0
            b["vx"] *= 1 - min(1.0, 3.2 * dt)
        # benda
        for it in self.items[:]:
            rect = pygame.Rect(int(it["x"]), int(it["y"]), it["w"], it["h"])
            qx, qy = gfx.closest_on_rect(b["x"], b["y"], rect)
            d = math.hypot(b["x"] - qx, b["y"] - qy)
            if d >= BIRD_R:
                continue
            if d < 0.001:
                nx, ny = 0.0, -1.0
            else:
                nx, ny = (b["x"] - qx) / d, (b["y"] - qy) / d
            spd = math.hypot(b["vx"], b["vy"])
            b["x"], b["y"] = qx + nx * BIRD_R, qy + ny * BIRD_R
            if spd > 110:
                self.damage(it, spd * (0.17 if it["k"] == "pig" else 0.14))
            alive = it in self.items
            vn = b["vx"] * nx + b["vy"] * ny
            if vn < 0:
                k = 1.25 if alive else 0.35
                b["vx"] -= k * vn * nx
                b["vy"] -= k * vn * ny
                b["vx"] *= 0.82
                b["vy"] *= 0.82
        # akhir terbang
        on_ground = b["y"] + BIRD_R >= GROUND_Y - 1
        if on_ground and abs(b["vx"]) < 30:
            self.rest_t += dt
        else:
            self.rest_t = 0.0
        if self.rest_t > 0.45 or self.fly_t > 7 or b["x"] > W + 60 or b["x"] < -60:
            self.fx.burst(b["x"], b["y"], 12, [(255, 255, 255), (230, 60, 60)], speed=180, life=0.5, size=6, gravity=0)
            self.phase = "settle"
            self.settle = 1.5
            self.bird = {"x": -200.0, "y": -200.0, "vx": 0.0, "vy": 0.0}

    def damage(self, it, dmg):
        it["hp"] -= dmg
        cx, cy = it["x"] + it["w"] / 2, it["y"] + it["h"] / 2
        if it["hp"] <= 0:
            if it in self.items:
                self.items.remove(it)
            if it["k"] == "pig":
                self.score += 1000
                self.floats.add(cx, cy - 30, "+1000", (255, 240, 120), 36)
                self.fx.burst(cx, cy, 26, [(130, 215, 100), (255, 255, 255), (90, 170, 70)], speed=300, life=0.7, size=7, gravity=200)
                self.shake = max(self.shake, 0.18)
            else:
                self.score += 50
                self.fx.burst(cx, cy, 14, [(190, 140, 80), (150, 100, 50), (230, 190, 120)], speed=240, life=0.7, size=6, gravity=500)
        else:
            self.fx.burst(cx, cy, 4, [(190, 140, 80), (255, 255, 255)], speed=120, life=0.3, size=4, gravity=300)

    def update_items(self, dt):
        for it in sorted(self.items, key=lambda i: -(i["y"] + i["h"])):
            bottom = it["y"] + it["h"]
            sup = None
            if bottom >= GROUND_Y - 0.5:
                sup = "ground"
            else:
                for o in self.items:
                    if o is it:
                        continue
                    if min(it["x"] + it["w"], o["x"] + o["w"]) - max(it["x"], o["x"]) > 4 and abs(o["y"] - bottom) < 3:
                        sup = o
                        break
            if sup is not None:
                it["vy"] = 0.0
                continue
            prev = bottom
            it["vy"] += GRAVITY * dt
            it["y"] += it["vy"] * dt
            bottom = it["y"] + it["h"]
            landed = None
            if bottom >= GROUND_Y:
                it["y"] = GROUND_Y - it["h"]
                landed = "ground"
            else:
                for o in self.items:
                    if o is it:
                        continue
                    if (min(it["x"] + it["w"], o["x"] + o["w"]) - max(it["x"], o["x"]) > 4
                            and prev <= o["y"] + 6 and bottom >= o["y"]):
                        it["y"] = o["y"] - it["h"]
                        landed = o
                        break
            if landed is not None:
                v = it["vy"]
                it["vy"] = 0.0
                if v > 260:
                    self.damage(it, v * 0.05)
                    if landed != "ground" and landed in self.items:
                        self.damage(landed, v * 0.11)

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        surf.blit(self.sky, (0, 0))
        gfx.draw_glow(surf, (1090, 90), 160, (255, 240, 170), 0.9)
        pygame.draw.circle(surf, (255, 248, 200), (1090, 90), 42)
        for c in self.clouds:
            surf.blit(self.cloud, (int(c[0]) - 100, int(c[1])))
        for i, hill in enumerate(self.hills):
            surf.blit(hill, (0, GROUND_Y - 200 + (0, 10)[i]))
        surf.blit(self.ground, (0, GROUND_Y))

        # burung menunggu
        for i in range(max(0, self.birds_left - (1 if self.phase == "aim" else 0))):
            surf.blit(pygame.transform.smoothscale(self.bird_img, (32, 32)), (30 + i * 38, GROUND_Y - 34))

        # ketapel (tiang belakang)
        sx, sy = SLING
        pygame.draw.line(surf, (92, 58, 28), (sx, GROUND_Y), (sx, sy + 40), 14)
        pygame.draw.line(surf, (92, 58, 28), (sx, sy + 40), (sx - 18, sy + 6), 10)
        pygame.draw.line(surf, (120, 78, 38), (sx, sy + 40), (sx + 18, sy + 6), 10)
        back = (sx - 18, sy + 8)
        front = (sx + 18, sy + 8)

        aiming = self.phase == "aim" and self.intro <= 0 and not self.over
        if aiming:
            pygame.draw.line(surf, (50, 25, 15), back, (self.bird["x"], self.bird["y"]), 6)

        # objek
        for it in self.items:
            self.draw_item(surf, it)

        # burung
        if self.phase in ("aim", "fly") and self.bird["x"] > -100:
            b = self.bird
            ang = 0.0
            if self.phase == "fly":
                ang = -math.degrees(math.atan2(b["vy"], b["vx"]))
            spr = pygame.transform.rotate(self.bird_img, ang) if ang else self.bird_img
            surf.blit(spr, spr.get_rect(center=(int(b["x"]), int(b["y"]))))
        if aiming:
            pygame.draw.line(surf, (50, 25, 15), front, (self.bird["x"], self.bird["y"]), 6)
            self.draw_trajectory(surf)
        pygame.draw.line(surf, (120, 78, 38), (sx, sy + 40), (sx + 18, sy + 6), 10)

    def draw_trajectory(self, surf):
        dx, dy = self.pull
        if math.hypot(dx, dy) < 12:
            return
        vx, vy = self.launch_vel(dx, dy)
        x0, y0 = SLING[0] + dx, SLING[1] + dy
        for i in range(1, 26):
            t = i * 0.065
            x = x0 + vx * t + 0.5 * self.wind * t * t
            y = y0 + vy * t + 0.5 * GRAVITY * t * t
            if y > GROUND_Y or x > W:
                break
            r = max(2, int(6 - i * 0.18))
            pygame.draw.circle(surf, (255, 255, 255), (int(x), int(y)), r)
            pygame.draw.circle(surf, (230, 60, 60), (int(x), int(y)), r, 1)

    def draw_item(self, surf, it):
        r = pygame.Rect(int(it["x"]), int(it["y"]), it["w"], it["h"])
        if it["k"] == "pig":
            hurt = 1 if it["hp"] < it["mhp"] * 0.6 else 0
            surf.blit(self.pigs[hurt], r)
            return
        frac = it["hp"] / it["mhp"]
        pygame.draw.rect(surf, (96, 60, 28), r, border_radius=3)
        pygame.draw.rect(surf, (196, 144, 84) if frac > 0.5 else (170, 124, 76), r.inflate(-4, -4), border_radius=2)
        if r.w > r.h:
            for x in range(r.x + 14, r.right - 6, 26):
                pygame.draw.line(surf, (160, 112, 62), (x, r.y + 4), (x, r.bottom - 4), 2)
        else:
            for y in range(r.y + 12, r.bottom - 6, 22):
                pygame.draw.line(surf, (160, 112, 62), (r.x + 4, y), (r.right - 4, y), 2)
        if frac < 0.55:
            pygame.draw.line(surf, (60, 36, 18), (r.x + 4, r.y + 4), (r.centerx, r.centery), 2)
            pygame.draw.line(surf, (60, 36, 18), (r.centerx, r.centery), (r.right - 5, r.bottom - 4), 2)

    def hud(self, surf):
        gfx.hud_stat(surf, 20, 14, "SKOR", self.score, self.ACCENT, w=190)
        gfx.hud_stat(surf, 220, 14, "LEVEL", f"{min(self.level + 1, 3)} / 3", (255, 255, 255), w=150)
        gfx.hud_stat(surf, 380, 14, "BURUNG", self.birds_left + (1 if self.phase == "aim" else 0), (255, 120, 100), w=150)
        # angin
        r = gfx.hud_stat(surf, W - 20, 14, "ANGIN", f"{abs(int(self.wind))}", (120, 210, 255), anchor="topright", w=170)
        d = 1 if self.wind >= 0 else -1
        cx, cy = r.right - 38, r.centery + 8
        ln = 6 + abs(self.wind) / 6
        pygame.draw.line(surf, (255, 255, 255), (cx - d * ln, cy), (cx + d * ln, cy), 3)
        pygame.draw.polygon(surf, (255, 255, 255), [(cx + d * (ln + 8), cy), (cx + d * ln, cy - 6), (cx + d * ln, cy + 6)])
        if self.phase == "aim" and self.playing:
            p = int(100 * math.hypot(*self.pull) / MAX_PULL)
            gfx.draw_bar(surf, (20, H - 28, 220, 12), p / 100.0, gfx.lerp_color((90, 235, 130), (255, 80, 80), p / 100.0),
                         border=(30, 40, 60))
            ui.draw_text(surf, f"Tenaga {p}%", 18, (20, 30, 50), (250, H - 22), "midleft", shadow=None)


def main():
    return run(AngryGame)


if __name__ == "__main__":
    main()
    pygame.quit()
