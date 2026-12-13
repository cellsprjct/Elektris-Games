"""Game 6: Labirin Hantu - makan semua titik, hindari hantu, makan power pellet untuk membalas."""
import math
import os
import random
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import gfx, ui  # noqa: E402
from common.framework import BaseGame, run  # noqa: E402

W, H = ui.GAME_W, ui.GAME_H
TILE = 38

# Setengah kiri labirin (16 kolom); separuh kanan dicerminkan otomatis -> 31 x 15.
# '#' dinding, '.' titik, 'o' power pellet, ' ' jalan kosong
_HALF = [
    "################",
    "#o.....#........",
    "#.####.#.######.",
    "#.#.............",
    "#.#.##.##.#####.",
    "#...##..........",
    "###.##.#.##.###.",
    "#.........      ",
    "###.##.#.##.###.",
    "#...##..........",
    "#.#.##.##.#####.",
    "#.#.............",
    "#.####.#.######.",
    "#o.....#........",
    "################",
]
MAZE = [row + row[-2::-1] for row in _HALF]
MCOLS, MROWS = len(MAZE[0]), len(MAZE)
OX = (W - MCOLS * TILE) // 2
OY = H - MROWS * TILE - 8

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
DIRS = (UP, LEFT, DOWN, RIGHT)
PLAYER_START = (15, 11)
HOME = (15, 7)
GHOST_COLORS = [(255, 70, 70), (255, 150, 220), (70, 230, 255), (255, 175, 60)]


def is_wall(x, y):
    return not (0 <= x < MCOLS and 0 <= y < MROWS) or MAZE[y][x] == "#"


class Mover:
    """Bergerak mulus dari tile ke tile."""

    def __init__(self, tile, speed):
        self.tx, self.ty = tile
        self.dx = self.dy = 0
        self.prog = 0.0
        self.speed = speed

    @property
    def pos(self):
        return self.tx + self.dx * self.prog, self.ty + self.dy * self.prog

    def reverse(self):
        if (self.dx or self.dy) and self.prog > 0:
            self.tx += self.dx
            self.ty += self.dy
            self.prog = 1 - self.prog
        self.dx, self.dy = -self.dx, -self.dy

    def advance(self, dt, choose, arrive):
        rem = dt * self.speed
        guard = 0
        while rem > 0 and guard < 8:
            guard += 1
            if not (self.dx or self.dy):
                self.dx, self.dy = choose(self)
                if not (self.dx or self.dy):
                    return
            need = 1.0 - self.prog
            if rem >= need:
                rem -= need
                self.tx += self.dx
                self.ty += self.dy
                self.prog = 0.0
                arrive(self)
                self.dx, self.dy = choose(self)
                if not (self.dx or self.dy):
                    return
            else:
                self.prog += rem
                rem = 0


class PacmanGame(BaseGame):
    KEY = "pacman"
    TITLE = "Labirin Hantu"
    HELP = "Stick / D-pad: arahkan Pacman"
    ACCENT = (255, 225, 40)

    def build(self):
        s = pygame.Surface((W, H))
        s.fill((6, 8, 22))
        for y in range(MROWS):
            for x in range(MCOLS):
                if MAZE[y][x] != "#":
                    continue
                r = pygame.Rect(OX + x * TILE, OY + y * TILE, TILE, TILE)
                pygame.draw.rect(s, (12, 20, 70), r)
        edge = (70, 120, 255)
        for y in range(MROWS):
            for x in range(MCOLS):
                if MAZE[y][x] != "#":
                    continue
                r = pygame.Rect(OX + x * TILE, OY + y * TILE, TILE, TILE)
                i = 3
                if not is_wall(x, y - 1):
                    pygame.draw.line(s, edge, (r.left, r.top + i), (r.right, r.top + i), 3)
                if not is_wall(x, y + 1):
                    pygame.draw.line(s, edge, (r.left, r.bottom - i - 1), (r.right, r.bottom - i - 1), 3)
                if not is_wall(x - 1, y):
                    pygame.draw.line(s, edge, (r.left + i, r.top), (r.left + i, r.bottom), 3)
                if not is_wall(x + 1, y):
                    pygame.draw.line(s, edge, (r.right - i - 1, r.top), (r.right - i - 1, r.bottom), 3)
        self.bg = s.convert()

    # ------------------------------------------------------------ state
    def on_reset(self):
        if not hasattr(self, "bg"):
            self.build()
        self.lives = 3
        self.level = 1
        self.new_level(first=True)

    def new_level(self, first=False):
        self.dots = {(x, y) for y in range(MROWS) for x in range(MCOLS) if MAZE[y][x] == "."}
        self.pellets = {(x, y) for y in range(MROWS) for x in range(MCOLS) if MAZE[y][x] == "o"}
        self.reset_positions()
        self.banner = 0.0 if first else 1.6
        self.mode_t = 0.0

    def reset_positions(self):
        self.pac = Mover(PLAYER_START, 6.2)
        self.want = LEFT
        self.face = 0.0
        self.dying = 0.0
        self.scared_t = 0.0
        self.ghost_combo = 0
        gs = 3.9 + 0.35 * min(self.level, 8)
        homes = [(15, 7), (13, 7), (17, 7), (11, 7)]
        self.ghosts = []
        for k in range(4):
            g = Mover(homes[k], gs)
            g.kind, g.state, g.wait, g.base = k, "wait", 0.4 + k * 2.2, gs
            self.ghosts.append(g)

    # ------------------------------------------------------------ AI
    def ghost_target(self, g):
        px, py = self.pac.tx, self.pac.ty
        if (self.mode_t % 22) < 5 and self.level < 6:   # fase menyebar
            return [(MCOLS - 2, 1), (1, 1), (MCOLS - 2, MROWS - 2), (1, MROWS - 2)][g.kind]
        d = (self.pac.dx, self.pac.dy)
        if g.kind == 0:
            return px, py
        if g.kind == 1:
            return px + d[0] * 4, py + d[1] * 4
        if g.kind == 2:
            r = self.ghosts[0]
            ax, ay = px + d[0] * 2, py + d[1] * 2
            return ax * 2 - r.tx, ay * 2 - r.ty
        if (g.tx - px) ** 2 + (g.ty - py) ** 2 > 64:
            return px, py
        return 1, MROWS - 2

    def ghost_choose(self, g):
        if g.state == "wait":
            return 0, 0
        back = (-g.dx, -g.dy)
        opts = [d for d in DIRS if not is_wall(g.tx + d[0], g.ty + d[1]) and d != back]
        if not opts:
            opts = [d for d in DIRS if not is_wall(g.tx + d[0], g.ty + d[1])]
        if not opts:
            return 0, 0
        if g.state == "scared":
            return random.choice(opts)
        tx, ty = HOME if g.state == "eyes" else self.ghost_target(g)
        return min(opts, key=lambda d: (g.tx + d[0] - tx) ** 2 + (g.ty + d[1] - ty) ** 2)

    def ghost_arrive(self, g):
        if g.state == "eyes" and (g.tx, g.ty) == HOME:
            g.state, g.wait, g.speed = "wait", 0.8, g.base

    def pac_choose(self, p):
        w = self.want
        if not is_wall(p.tx + w[0], p.ty + w[1]):
            return w
        cur = (p.dx, p.dy)
        if (cur[0] or cur[1]) and not is_wall(p.tx + cur[0], p.ty + cur[1]):
            return cur
        return 0, 0

    def pac_arrive(self, p):
        t = (p.tx, p.ty)
        px, py = self.tile_center(p.tx, p.ty)
        if t in self.dots:
            self.dots.discard(t)
            self.score += 10
        elif t in self.pellets:
            self.pellets.discard(t)
            self.score += 50
            self.scared_t = max(3.0, 7.5 - 0.6 * self.level)
            self.ghost_combo = 0
            self.fx.burst(px, py, 20, [(120, 200, 255), (255, 255, 255)], speed=260, life=0.6, size=6, gravity=0)
            for g in self.ghosts:
                if g.state == "normal":
                    g.state, g.speed = "scared", g.base * 0.62
                    g.reverse()

    @staticmethod
    def tile_center(x, y):
        return OX + (x + 0.5) * TILE, OY + (y + 0.5) * TILE

    # ------------------------------------------------------------ logika
    def idle(self, dt):
        pass

    def step(self, dt, ctl):
        if self.banner > 0:
            self.banner -= dt
            return
        if self.dying > 0:
            self.dying -= dt
            if self.dying <= 0:
                if self.lives <= 0:
                    self.lose("GAME OVER", f"Level {self.level}  -  hantu terlalu cepat!")
                else:
                    self.reset_positions()
                    self.banner = 0.8
            return

        self.mode_t += dt
        ax, ay = ctl.axis_x(deadzone=0.4), ctl.axis_y(deadzone=0.4)
        new = None
        if abs(ax) >= abs(ay) and abs(ax) > 0.4:
            new = RIGHT if ax > 0 else LEFT
        elif abs(ay) > 0.4:
            new = DOWN if ay > 0 else UP
        if new:
            self.want = new
            if (self.pac.dx, self.pac.dy) == (-new[0], -new[1]):
                self.pac.reverse()

        self.pac.advance(dt, self.pac_choose, self.pac_arrive)
        if self.pac.dx or self.pac.dy:
            self.face = math.atan2(self.pac.dy, self.pac.dx)

        if self.scared_t > 0:
            self.scared_t -= dt
            if self.scared_t <= 0:
                for g in self.ghosts:
                    if g.state == "scared":
                        g.state, g.speed = "normal", g.base

        for g in self.ghosts:
            if g.state == "wait":
                g.wait -= dt
                if g.wait <= 0:
                    g.state = "normal" if self.scared_t <= 0 else "scared"
                    g.speed = g.base if g.state == "normal" else g.base * 0.62
                continue
            if g.state == "eyes":
                g.speed = 9.0
            g.advance(dt, self.ghost_choose, self.ghost_arrive)

        # tabrakan
        pxp, pyp = self.pac.pos
        for g in self.ghosts:
            if g.state in ("wait", "eyes"):
                continue
            gx, gy = g.pos
            if (gx - pxp) ** 2 + (gy - pyp) ** 2 < 0.42:
                cx, cy = self.tile_center(gx, gy)
                if g.state == "scared":
                    self.ghost_combo += 1
                    pts = 200 * (2 ** (self.ghost_combo - 1))
                    self.score += pts
                    g.state = "eyes"
                    self.floats.add(cx, cy - 10, f"+{pts}", (120, 220, 255), 32)
                    self.fx.burst(cx, cy, 24, [GHOST_COLORS[g.kind], (255, 255, 255)], speed=300, life=0.6, size=6, gravity=0)
                else:
                    self.lives -= 1
                    self.dying = 1.3
                    self.shake = 0.3
                    self.fx.burst(*self.tile_center(pxp, pyp), 30, [(255, 225, 40), (255, 255, 255)], speed=300, life=0.9, size=6, gravity=120)
                break

        if not self.dots and not self.pellets:
            self.level += 1
            self.score += 500
            self.floats.add(W // 2, H // 2, "LEVEL SELESAI +500", (255, 225, 40), 44, 1.5)
            self.new_level()

    # ------------------------------------------------------------ gambar
    def draw_pac(self, surf):
        x, y = self.tile_center(*self.pac.pos)
        r = TILE // 2 - 3
        moving = bool(self.pac.dx or self.pac.dy)
        m = 0.06 + 0.34 * abs(math.sin(self.t * 13)) if moving else 0.28
        if self.dying > 0 or (self.lives <= 0 and self.over):
            k = 1 - max(0.0, self.dying) / 1.3
            m = 0.3 + k * (math.pi - 0.3)
        pts = [(x, y)]
        for i in range(21):
            a = self.face + m + (2 * math.pi - 2 * m) * i / 20
            pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
        gfx.draw_glow(surf, (x, y), 40, (255, 225, 40), 0.5)
        pygame.draw.polygon(surf, (255, 225, 30), pts)
        if m < 2.8:
            pygame.draw.circle(surf, (20, 20, 30), (int(x + math.cos(self.face - 1.1) * r * 0.5),
                                                    int(y + math.sin(self.face - 1.1) * r * 0.5)), 3)

    def draw_ghost(self, surf, g):
        x, y = self.tile_center(*g.pos)
        r = TILE // 2 - 3
        col = GHOST_COLORS[g.kind]
        bob = int(math.sin(self.t * 10 + g.kind) * 2) if g.state == "wait" else 0
        y += bob
        look = (g.dx, g.dy)
        if g.state != "eyes":
            if g.state == "scared":
                flash = self.scared_t < 2.0 and int(self.t * 8) % 2 == 0
                col = (240, 240, 255) if flash else (40, 70, 255)
            pygame.draw.circle(surf, col, (int(x), int(y - 2)), r)
            pygame.draw.rect(surf, col, (int(x - r), int(y - 2), r * 2, r))
            ph = int(self.t * 10) % 2
            for i in range(3):
                bx = x - r + (i + 0.5) * (2 * r / 3)
                pygame.draw.polygon(surf, col, [(bx - r / 3, y + r - 3), (bx + r / 3, y + r - 3), (bx + (3 if ph else -3), y + r + 4)])
        if g.state == "scared":
            ec = (255, 230, 230) if col[0] < 100 else (200, 40, 40)
            for ex in (-6, 6):
                pygame.draw.circle(surf, ec, (int(x + ex), int(y - 5)), 3)
            pts = [(x - 9 + i * 3, y + 6 + (3 if i % 2 else 0)) for i in range(7)]
            pygame.draw.lines(surf, ec, False, pts, 2)
        else:
            for ex in (-6, 6):
                pygame.draw.circle(surf, (255, 255, 255), (int(x + ex), int(y - 5)), 5)
                pygame.draw.circle(surf, (20, 30, 160), (int(x + ex + look[0] * 2), int(y - 5 + look[1] * 2)), 2)

    def render(self, surf):
        surf.blit(self.bg, (0, 0))
        pulse = 0.5 + 0.5 * math.sin(self.t * 8)
        for (x, y) in self.dots:
            cx, cy = self.tile_center(x, y)
            pygame.draw.circle(surf, (255, 215, 150), (int(cx), int(cy)), 3)
        for (x, y) in self.pellets:
            cx, cy = self.tile_center(x, y)
            gfx.draw_glow(surf, (cx, cy), 22, (255, 230, 160), 0.7)
            pygame.draw.circle(surf, (255, 235, 180), (int(cx), int(cy)), int(7 + 3 * pulse))
        for g in self.ghosts:
            self.draw_ghost(surf, g)
        if not (self.over and self.lives <= 0 and self.dying <= 0):
            self.draw_pac(surf)
        if self.banner > 0 and self.playing:
            ui.draw_text(surf, f"LEVEL {self.level}", 56, ui.GOLD, (W // 2, OY + 7 * TILE + TILE // 2 + 38), off=3)

    def hud(self, surf):
        ui.draw_text(surf, "SKOR", 18, ui.DIM, (30, 12), "topleft", shadow=None)
        ui.draw_text(surf, str(self.score), 34, ui.WHITE, (30, 28), "topleft")
        ui.draw_text(surf, f"LEVEL {self.level}", 32, ui.GOLD, (W // 2, 26))
        ui.draw_text(surf, "TERBAIK", 18, ui.DIM, (W - 30, 12), "topright", shadow=None)
        ui.draw_text(surf, str(self.best), 34, ui.WHITE, (W - 30, 28), "topright")
        for i in range(max(0, self.lives)):
            x, y = 250 + i * 34, 30
            pts = [(x, y)] + [(x + math.cos(0.4 + 5.5 * k / 12) * 12, y + math.sin(0.4 + 5.5 * k / 12) * 12) for k in range(13)]
            pygame.draw.polygon(surf, (255, 225, 30), pts)
        if self.scared_t > 0:
            gfx.draw_bar(surf, (W // 2 - 110, 48, 220, 8), self.scared_t / 7.5, (90, 150, 255))


def main():
    return run(PacmanGame)


if __name__ == "__main__":
    main()
    pygame.quit()
