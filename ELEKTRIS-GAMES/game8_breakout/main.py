"""Game 8: Bola Memantul - hancurkan semua bata, tangkap power-up."""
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
PAD_Y = H - 56
PAD_H = 16
BALL_R = 9
BCOLS, BW, BH, BGAP = 12, 88, 28, 6
BX0 = (W - (BCOLS * (BW + BGAP) - BGAP)) // 2
BY0 = 96
ROW_COLORS = [(255, 70, 90), (255, 140, 60), (255, 210, 60), (90, 220, 120), (60, 190, 255), (150, 110, 255), (255, 110, 200), (200, 200, 220)]
POWER = {"W": ((60, 200, 255), "LEBAR"), "M": ((255, 210, 60), "BOLA x3"), "S": ((150, 120, 255), "LAMBAT"), "L": ((255, 90, 120), "+NYAWA")}


class BreakoutGame(BaseGame):
    KEY = "breakout"
    TITLE = "Bola Memantul"
    HELP = "Stick kiri / kanan: paddle     A: luncurkan bola"
    ACCENT = (255, 150, 60)

    def build(self):
        s = gfx.vgradient(W, H, (14, 18, 50), (6, 8, 22)).copy()
        for x in range(0, W, 80):
            pygame.draw.line(s, (18, 26, 64), (x, 0), (x, H))
        for y in range(0, H, 80):
            pygame.draw.line(s, (18, 26, 64), (0, y), (W, y))
        pygame.draw.rect(s, (60, 80, 170), (0, 0, W, H), 4)
        self.bg = s.convert()

    def on_reset(self):
        if not hasattr(self, "bg"):
            self.build()
        self.level = 1
        self.lives = 3
        self.pw = 130.0
        self.wide_t = self.slow_t = 0.0
        self.px = W / 2.0
        self.caps = []
        self.build_bricks()
        self.new_ball()

    def build_bricks(self):
        rows = min(8, 4 + self.level)
        self.bricks = []
        for r in range(rows):
            for c in range(BCOLS):
                if self.level >= 3 and r % 3 == 2 and c % 4 == 1:
                    continue
                hp = 2 if r < min(2 + self.level // 2, rows - 1) else 1
                self.bricks.append({"r": pygame.Rect(BX0 + c * (BW + BGAP), BY0 + r * (BH + BGAP), BW, BH), "hp": hp, "row": r})

    def base_speed(self):
        return min(820, 470 + 45 * (self.level - 1))

    def new_ball(self):
        self.balls = [{"x": self.px, "y": PAD_Y - BALL_R - 2, "vx": 0.0, "vy": 0.0, "stuck": True, "tr": []}]
        self.stuck_t = 2.5

    # ------------------------------------------------------------ logika
    def launch(self, b):
        a = math.radians(random.uniform(-25, 25))
        sp = self.base_speed()
        b["vx"], b["vy"], b["stuck"] = math.sin(a) * sp, -math.cos(a) * sp, False

    def step(self, dt, ctl):
        self.px = gfx.clamp(self.px + ctl.axis_x(deadzone=0.12) * 820 * dt, self.pw / 2, W - self.pw / 2)
        self.wide_t = max(0.0, self.wide_t - dt)
        self.slow_t = max(0.0, self.slow_t - dt)
        target = 200.0 if self.wide_t > 0 else 130.0
        self.pw += (target - self.pw) * min(1, dt * 8)
        pad = pygame.Rect(int(self.px - self.pw / 2), PAD_Y, int(self.pw), PAD_H)

        self.stuck_t -= dt
        for b in self.balls[:]:
            if b["stuck"]:
                b["x"], b["y"] = self.px, PAD_Y - BALL_R - 2
                if ctl.button_pressed(BTN_A) or self.stuck_t <= 0:
                    self.launch(b)
                continue
            spd = math.hypot(b["vx"], b["vy"])
            f = 0.6 if self.slow_t > 0 else 1.0
            n = max(1, int(spd * f * dt / 5) + 1)
            for _ in range(n):
                b["x"] += b["vx"] * f * dt / n
                b["y"] += b["vy"] * f * dt / n
                self.collide(b, pad)
            b["tr"].append((b["x"], b["y"]))
            if len(b["tr"]) > 8:
                b["tr"].pop(0)
            if b["y"] > H + 30:
                self.balls.remove(b)

        if not self.balls:
            self.lives -= 1
            self.shake = 0.25
            if self.lives <= 0:
                self.lose("GAME OVER", f"Level {self.level}  -  nyawa habis")
            else:
                self.new_ball()

        for c in self.caps[:]:
            c["y"] += 190 * dt
            r = pygame.Rect(int(c["x"] - 26), int(c["y"] - 12), 52, 24)
            if r.colliderect(pad):
                self.caps.remove(c)
                self.apply_power(c["k"])
            elif c["y"] > H + 30:
                self.caps.remove(c)

        if not self.bricks:
            self.level += 1
            self.score += 300
            self.floats.add(W // 2, H // 2, f"LEVEL {self.level}!  +300", (255, 225, 60), 54, 1.6)
            self.caps = []
            self.build_bricks()
            self.new_ball()

    def collide(self, b, pad):
        x, y = b["x"], b["y"]
        if x < BALL_R:
            b["x"], b["vx"] = BALL_R, abs(b["vx"])
        elif x > W - BALL_R:
            b["x"], b["vx"] = W - BALL_R, -abs(b["vx"])
        if y < BALL_R + 4:
            b["y"], b["vy"] = BALL_R + 4, abs(b["vy"])
        if b["vy"] > 0 and gfx.circle_hits_rect(b["x"], b["y"], BALL_R, pad):
            off = gfx.clamp((b["x"] - pad.centerx) / (pad.w / 2), -1, 1)
            sp = max(self.base_speed(), math.hypot(b["vx"], b["vy"]))
            a = off * math.radians(62)
            b["vx"], b["vy"] = math.sin(a) * sp, -math.cos(a) * sp
            b["y"] = pad.top - BALL_R - 1
            self.fx.burst(b["x"], pad.top, 6, (255, 255, 255), speed=120, life=0.25, size=3, gravity=0, angle=-math.pi / 2, spread=1.4)
        for br in self.bricks:
            r = br["r"]
            if not gfx.circle_hits_rect(b["x"], b["y"], BALL_R, r):
                continue
            qx, qy = gfx.closest_on_rect(b["x"], b["y"], r)
            nx, ny = b["x"] - qx, b["y"] - qy
            if abs(nx) > abs(ny):
                b["vx"] = abs(b["vx"]) * (1 if nx > 0 else -1)
            else:
                b["vy"] = abs(b["vy"]) * (1 if ny > 0 else -1)
            br["hp"] -= 1
            col = ROW_COLORS[br["row"] % len(ROW_COLORS)]
            if br["hp"] <= 0:
                self.bricks.remove(br)
                self.score += 20
                self.fx.burst(r.centerx, r.centery, 12, [col, (255, 255, 255)], speed=220, life=0.5, size=6, gravity=350)
                if random.random() < 0.16:
                    self.caps.append({"x": r.centerx, "y": r.centery, "k": random.choice("WMSL")})
            else:
                self.score += 5
                self.fx.burst(r.centerx, r.centery, 4, (255, 255, 255), speed=120, life=0.2, size=3, gravity=0)
            break

    def apply_power(self, k):
        col, label = POWER[k]
        self.floats.add(self.px, PAD_Y - 40, label, col, 32)
        self.score += 25
        if k == "W":
            self.wide_t = 12.0
        elif k == "S":
            self.slow_t = 8.0
        elif k == "L":
            self.lives = min(5, self.lives + 1)
        else:
            src = [b for b in self.balls if not b["stuck"]] or self.balls
            b0 = src[0]
            for ang in (-0.5, 0.5):
                sp = math.hypot(b0["vx"], b0["vy"]) or self.base_speed()
                a = math.atan2(b0["vy"], b0["vx"]) + ang
                self.balls.append({"x": b0["x"], "y": b0["y"], "vx": math.cos(a) * sp, "vy": math.sin(a) * sp, "stuck": False, "tr": []})

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        surf.blit(self.bg, (0, 0))
        for br in self.bricks:
            r = br["r"]
            col = ROW_COLORS[br["row"] % len(ROW_COLORS)]
            if br["hp"] == 2:
                pygame.draw.rect(surf, (230, 235, 255), r.inflate(4, 4), border_radius=7)
            pygame.draw.rect(surf, gfx.shade(col, 0.55), r, border_radius=6)
            pygame.draw.rect(surf, col, (r.x, r.y, r.w, r.h - 5), border_radius=6)
            pygame.draw.rect(surf, gfx.shade(col, 1.35), (r.x + 5, r.y + 3, r.w - 10, 5), border_radius=3)

        for c in self.caps:
            col, _ = POWER[c["k"]]
            r = pygame.Rect(0, 0, 52, 24)
            r.center = (int(c["x"]), int(c["y"]))
            gfx.draw_glow(surf, r.center, 40, col, 0.7)
            pygame.draw.rect(surf, col, r, border_radius=12)
            pygame.draw.rect(surf, (255, 255, 255), r, 2, border_radius=12)
            ui.draw_text(surf, c["k"], 22, (10, 14, 34), r.center, shadow=None)

        pad = pygame.Rect(int(self.px - self.pw / 2), PAD_Y, int(self.pw), PAD_H)
        gfx.draw_glow(surf, pad.center, 110, (0, 200, 255), 0.5)
        pygame.draw.rect(surf, (20, 90, 150), pad.inflate(0, 6), border_radius=9)
        pygame.draw.rect(surf, (0, 205, 255), pad, border_radius=8)
        pygame.draw.rect(surf, (200, 245, 255), (pad.x + 8, pad.y + 3, pad.w - 16, 4), border_radius=2)

        for b in self.balls:
            for i, (x, y) in enumerate(b["tr"]):
                pygame.draw.circle(surf, gfx.lerp_color((20, 30, 70), (150, 190, 255), i / 8), (int(x), int(y)), max(2, int(BALL_R * i / 9)))
            gfx.draw_glow(surf, (b["x"], b["y"]), 30, (255, 255, 255), 0.6)
            pygame.draw.circle(surf, (255, 255, 255), (int(b["x"]), int(b["y"])), BALL_R)

    def hud(self, surf):
        gfx.hud_stat(surf, 20, 14, "SKOR", self.score, self.ACCENT, w=190)
        gfx.hud_stat(surf, W - 20, 14, "TERBAIK", self.best, ui.GOLD, anchor="topright", w=190)
        ui.draw_text(surf, f"LEVEL {self.level}", 34, ui.WHITE, (W // 2, 30))
        for i in range(self.lives):
            x = W // 2 - (self.lives - 1) * 16 + i * 32
            pygame.draw.circle(surf, (255, 90, 120), (x - 4, 64), 8)
            pygame.draw.circle(surf, (255, 90, 120), (x + 4, 64), 8)
            pygame.draw.polygon(surf, (255, 90, 120), [(x - 12, 67), (x + 12, 67), (x, 80)])
        if self.wide_t > 0:
            ui.draw_text(surf, f"LEBAR {int(self.wide_t) + 1}", 20, POWER["W"][0], (230, H - 20), shadow=None)
        if self.slow_t > 0:
            ui.draw_text(surf, f"LAMBAT {int(self.slow_t) + 1}", 20, POWER["S"][0], (W - 230, H - 20), shadow=None)
        if any(b["stuck"] for b in self.balls) and self.playing and int(self.t * 3) % 2 == 0:
            ui.draw_text(surf, "Tekan A untuk meluncurkan", 24, ui.WHITE, (W // 2, PAD_Y - 60))


def main():
    return run(BreakoutGame)


if __name__ == "__main__":
    main()
    pygame.quit()
