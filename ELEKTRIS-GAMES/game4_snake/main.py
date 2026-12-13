"""Game 4: Ular Lapar - makan buah, hindari batu dan ekor sendiri."""
import math
import os
import random
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import gfx, ui  # noqa: E402
from common.framework import BaseGame, run  # noqa: E402

W, H = ui.GAME_W, ui.GAME_H
CELL = 30
COLS, ROWS = W // CELL, H // CELL          # 42 x 21
OX = (W - COLS * CELL) // 2
OY = (H - ROWS * CELL) // 2
DIRS = {(1, 0), (-1, 0), (0, 1), (0, -1)}


def cell_rect(c, pad=2):
    return pygame.Rect(OX + c[0] * CELL + pad, OY + c[1] * CELL + pad, CELL - pad * 2, CELL - pad * 2)


class SnakeGame(BaseGame):
    KEY = "snake"
    TITLE = "Ular Lapar"
    HELP = "Stick / D-pad: arahkan ular"
    ACCENT = (80, 235, 130)

    def build(self):
        s = pygame.Surface((W, H))
        s.fill((10, 16, 28))
        for cx in range(COLS):
            for cy in range(ROWS):
                col = (17, 27, 44) if (cx + cy) % 2 == 0 else (20, 32, 52)
                pygame.draw.rect(s, col, (OX + cx * CELL, OY + cy * CELL, CELL, CELL))
        pygame.draw.rect(s, (60, 130, 90), (OX, OY, COLS * CELL, ROWS * CELL), 3)
        self.bg = s.convert()

    def on_reset(self):
        if not hasattr(self, "bg"):
            self.build()
        cy = ROWS // 2
        self.snake = [(COLS // 2 - i, cy) for i in range(4)]
        self.dir = (1, 0)
        self.queue = []
        self.prev_want = None
        self.timer = 0.0
        self.eaten = 0
        self.rocks = []
        self.bonus = None
        self.food = (0, 0)
        for _ in range(6):
            self.add_rock()
        self.food = self.free_cell()

    def interval(self):
        return max(0.065, 0.135 - self.eaten * 0.0028)

    def free_cell(self, min_head_dist=0):
        taken = set(self.snake) | set(self.rocks) | {self.food}
        if self.bonus:
            taken.add(self.bonus[0])
        hx, hy = self.snake[0]
        for _ in range(400):
            c = (random.randrange(COLS), random.randrange(ROWS))
            if c in taken:
                continue
            if min_head_dist and (abs(c[0] - hx) < min_head_dist and abs(c[1] - hy) < min_head_dist):
                continue
            if abs(c[1] - hy) <= 1 and min_head_dist:
                continue
            return c
        return (0, 0)

    def add_rock(self):
        if len(self.rocks) < 24:
            self.rocks.append(self.free_cell(7))

    # ------------------------------------------------------------ logika
    def want_dir(self, ctl):
        ax, ay = ctl.axis_x(deadzone=0.5), ctl.axis_y(deadzone=0.5)
        if abs(ax) >= abs(ay) and abs(ax) > 0.5:
            return (1 if ax > 0 else -1, 0)
        if abs(ay) > 0.5:
            return (0, 1 if ay > 0 else -1)
        return None

    def step(self, dt, ctl):
        want = self.want_dir(ctl)
        if want and want != self.prev_want:
            last = self.queue[-1] if self.queue else self.dir
            if want != last and want != (-last[0], -last[1]) and len(self.queue) < 2:
                self.queue.append(want)
        self.prev_want = want

        if self.bonus:
            self.bonus[1] -= dt
            if self.bonus[1] <= 0:
                self.bonus = None

        self.timer += dt
        if self.timer < self.interval():
            return
        self.timer -= self.interval()
        if self.queue:
            self.dir = self.queue.pop(0)
        hx, hy = self.snake[0]
        nh = ((hx + self.dir[0]) % COLS, (hy + self.dir[1]) % ROWS)
        body = self.snake[:-1]  # ekor akan bergerak, jadi aman
        if nh in body or nh in self.rocks:
            self.crash(nh)
            return
        self.snake.insert(0, nh)
        if nh == self.food:
            self.eaten += 1
            self.score += 10
            self.eat_fx(nh, "+10", (255, 90, 90))
            self.food = self.free_cell()
            if self.eaten % 4 == 0:
                self.add_rock()
            if self.eaten % 5 == 0 and not self.bonus:
                self.bonus = [self.free_cell(), 7.0]
        elif self.bonus and nh == self.bonus[0]:
            self.score += 30
            self.eat_fx(nh, "+30", (255, 215, 0))
            self.bonus = None
            self.snake.append(self.snake[-1])
        else:
            self.snake.pop()

    def eat_fx(self, c, text, color):
        r = cell_rect(c)
        self.fx.burst(r.centerx, r.centery, 16, [color, (255, 255, 255)], speed=220, life=0.5, size=5, gravity=100)
        self.floats.add(r.centerx, r.centery - 20, text, color, 30)

    def crash(self, cell):
        for i, seg in enumerate(self.snake):
            if i % 2 == 0:
                r = cell_rect(seg)
                self.fx.burst(r.centerx, r.centery, 3, [(60, 255, 140), (0, 160, 80)], speed=200, life=0.8, size=6, gravity=200)
        r = cell_rect(cell)
        self.fx.burst(r.centerx, r.centery, 18, [(255, 255, 255), (255, 200, 60)], speed=260, life=0.5, size=5, gravity=0)
        self.lose("GAME OVER", f"Panjang ular: {len(self.snake)}", shake=0.35)

    # ------------------------------------------------------------ gambar
    def render(self, surf):
        surf.blit(self.bg, (0, 0))

        for c in self.rocks:
            r = cell_rect(c, 1)
            pygame.draw.rect(surf, (30, 34, 46), r.move(2, 3), border_radius=9)
            pygame.draw.rect(surf, (112, 118, 136), r, border_radius=9)
            pygame.draw.rect(surf, (150, 156, 176), (r.x + 4, r.y + 3, r.w - 12, 7), border_radius=4)
            pygame.draw.line(surf, (80, 85, 100), (r.centerx - 3, r.centery + 1), (r.centerx + 5, r.bottom - 6), 2)

        # buah (apel)
        r = cell_rect(self.food, 1)
        bob = int(math.sin(self.t * 5) * 2)
        gfx.draw_glow(surf, (r.centerx, r.centery), 34, (255, 60, 60), 0.6)
        pygame.draw.circle(surf, (210, 30, 40), (r.centerx, r.centery + 2 + bob), 12)
        pygame.draw.circle(surf, (255, 90, 90), (r.centerx - 3, r.centery - 1 + bob), 8)
        pygame.draw.circle(surf, (255, 255, 255), (r.centerx - 5, r.centery - 3 + bob), 2)
        pygame.draw.ellipse(surf, (80, 200, 70), (r.centerx, r.y - 2 + bob, 10, 6))
        pygame.draw.line(surf, (90, 60, 30), (r.centerx, r.y + 4 + bob), (r.centerx, r.y - 1 + bob), 2)

        # bintang bonus
        if self.bonus:
            r = cell_rect(self.bonus[0], 0)
            pulse = 1 + 0.15 * math.sin(self.t * 9)
            gfx.draw_glow(surf, r.center, 40, (255, 215, 0), 0.9)
            pts = []
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                rad = (14 if i % 2 == 0 else 6) * pulse
                pts.append((r.centerx + math.cos(a) * rad, r.centery + math.sin(a) * rad))
            pygame.draw.polygon(surf, (255, 215, 0), pts)
            pygame.draw.polygon(surf, (255, 250, 190), pts, 2)
            if self.bonus[1] < 2.5 and int(self.t * 8) % 2 == 0:
                pygame.draw.circle(surf, (255, 255, 255), r.center, 20, 2)

        # badan ular: ekor -> kepala (gradasi warna)
        n = len(self.snake)
        for i in range(n - 1, -1, -1):
            seg = self.snake[i]
            col = gfx.lerp_color((70, 255, 150), (0, 120, 70), i / max(1, n - 1))
            r = cell_rect(seg, 2 if i else 1)
            if i < n - 1:
                prev = self.snake[i + 1]
                if abs(prev[0] - seg[0]) <= 1 and abs(prev[1] - seg[1]) <= 1:
                    pygame.draw.rect(surf, col, r.union(cell_rect(prev, 3)))
            pygame.draw.rect(surf, col, r, border_radius=10 if i else 12)
            if i % 2 == 0 and i:
                pygame.draw.circle(surf, gfx.shade(col, 1.2), (r.centerx, r.centery), 4)

        # kepala: mata + lidah
        h = cell_rect(self.snake[0], 1)
        dx, dy = self.dir
        px, py = -dy, dx
        for side in (-1, 1):
            ex = h.centerx + dx * 5 + px * 6 * side
            ey = h.centery + dy * 5 + py * 6 * side
            pygame.draw.circle(surf, (255, 255, 255), (ex, ey), 5)
            pygame.draw.circle(surf, (10, 10, 20), (ex + dx * 2, ey + dy * 2), 2)
        if int(self.t * 4) % 5 == 0:
            tip = (h.centerx + dx * 24, h.centery + dy * 24)
            pygame.draw.line(surf, (255, 70, 90), (h.centerx + dx * 12, h.centery + dy * 12), tip, 2)

    def hud(self, surf):
        gfx.hud_stat(surf, 20, 14, "SKOR", self.score, self.ACCENT, w=170)
        gfx.hud_stat(surf, W - 20, 14, "TERBAIK", self.best, ui.GOLD, anchor="topright", w=170)
        ui.draw_text(surf, f"Panjang {len(self.snake)}", 22, ui.WHITE, (W // 2, 24))


def main():
    return run(SnakeGame)


if __name__ == "__main__":
    main()
    pygame.quit()
