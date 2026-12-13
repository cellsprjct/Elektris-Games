"""Ikon vektor kecil untuk kartu menu (digambar dengan kode, tanpa file gambar)."""
import math

import pygame

D = pygame.draw


def _p(cx, cy, u, x, y):
    return (int(cx + x * u), int(cy + y * u))


def flappy(s, cx, cy, u, t):
    cy += math.sin(t * 5) * 3 * u
    D.ellipse(s, (255, 214, 50), (cx - 30 * u, cy - 24 * u, 60 * u, 48 * u))
    D.ellipse(s, (240, 160, 30), (cx - 28 * u, cy - 4 * u, 34 * u, 24 * u))
    wy = math.sin(t * 12) * 6 * u
    D.ellipse(s, (255, 240, 170), (cx - 22 * u, cy - 6 * u + wy, 30 * u, 18 * u))
    D.circle(s, (255, 255, 255), _p(cx, cy, u, 14, -9), int(9 * u))
    D.circle(s, (20, 20, 30), _p(cx, cy, u, 17, -9), int(4.5 * u))
    D.polygon(s, (255, 120, 40), [_p(cx, cy, u, 26, -2), _p(cx, cy, u, 46, 4), _p(cx, cy, u, 26, 12)])


def racing(s, cx, cy, u, t):
    cy += math.sin(t * 6) * 2 * u
    for dx in (-26, 26):
        for dy in (-24, 24):
            D.rect(s, (25, 25, 30), (cx + dx * u - 6 * u, cy + dy * u - 10 * u, 12 * u, 20 * u), border_radius=3)
    D.rect(s, (0, 190, 255), (cx - 22 * u, cy - 44 * u, 44 * u, 88 * u), border_radius=int(14 * u))
    D.rect(s, (255, 255, 255), (cx - 3 * u, cy - 42 * u, 6 * u, 84 * u))
    D.rect(s, (20, 40, 70), (cx - 16 * u, cy - 14 * u, 32 * u, 20 * u), border_radius=int(5 * u))
    D.circle(s, (255, 240, 150), _p(cx, cy, u, -14, -40), int(4 * u))
    D.circle(s, (255, 240, 150), _p(cx, cy, u, 14, -40), int(4 * u))


def shooter(s, cx, cy, u, t):
    for r, c in ((42, (240, 240, 245)), (32, (230, 60, 60)), (22, (240, 240, 245)), (12, (230, 60, 60))):
        D.circle(s, c, (int(cx), int(cy)), int(r * u))
    k = 1 + 0.1 * math.sin(t * 6)
    col = (0, 255, 200)
    D.circle(s, col, (int(cx), int(cy)), int(30 * u * k), 2)
    D.line(s, col, _p(cx, cy, u, -52 * k, 0), _p(cx, cy, u, 52 * k, 0), 3)
    D.line(s, col, _p(cx, cy, u, 0, -52 * k), _p(cx, cy, u, 0, 52 * k), 3)


def snake(s, cx, cy, u, t):
    pts = []
    for i in range(9):
        x = -44 + i * 11
        y = math.sin(i * 0.9 + t * 4) * 14
        pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        g = 120 + i * 16
        D.circle(s, (20, min(255, g), 90), _p(cx, cy, u, x, y), int((9 + i * 0.5) * u))
    hx, hy = pts[-1]
    D.circle(s, (255, 255, 255), _p(cx, cy, u, hx + 3, hy - 5), int(4 * u))
    D.circle(s, (10, 10, 10), _p(cx, cy, u, hx + 4, hy - 5), int(2 * u))
    D.circle(s, (255, 70, 70), _p(cx, cy, u, 48, -22), int(7 * u))


def pong(s, cx, cy, u, t):
    off = math.sin(t * 3) * 14 * u
    D.rect(s, (0, 255, 200), (cx - 46 * u, cy - 28 * u + off, 10 * u, 56 * u), border_radius=4)
    D.rect(s, (255, 90, 90), (cx + 36 * u, cy - 28 * u - off, 10 * u, 56 * u), border_radius=4)
    bx = math.sin(t * 3) * 22 * u
    D.circle(s, (255, 255, 255), (int(cx + bx), int(cy + off * 0.5)), int(7 * u))
    for i in range(-3, 4):
        D.rect(s, (80, 90, 140), (cx - 1.5 * u, cy + i * 14 * u - 4 * u, 3 * u, 8 * u))


def pacman(s, cx, cy, u, t):
    m = abs(math.sin(t * 8)) * 0.45 + 0.05
    r = 30 * u
    pts = [(cx - 14 * u, cy)]
    for i in range(0, 21):
        a = m * math.pi + i / 20 * (2 * math.pi - 2 * m * math.pi)
        pts.append((cx - 14 * u + math.cos(a) * r, cy + math.sin(a) * r))
    D.polygon(s, (255, 225, 30), pts)
    D.circle(s, (20, 20, 20), _p(cx, cy, u, -10, -16), int(3.5 * u))
    for i in range(3):
        D.circle(s, (255, 220, 160), _p(cx, cy, u, 28 + i * 14 - (t * 20 % 14), 0), int(3.5 * u))


def angry(s, cx, cy, u, t):
    D.line(s, (110, 70, 30), _p(cx, cy, u, -34, 44), _p(cx, cy, u, -34, 14), int(7 * u))
    D.line(s, (110, 70, 30), _p(cx, cy, u, -34, 18), _p(cx, cy, u, -48, -6), int(6 * u))
    D.line(s, (110, 70, 30), _p(cx, cy, u, -34, 18), _p(cx, cy, u, -20, -6), int(6 * u))
    bx, by = 6 + math.sin(t * 3) * 6, -4 - abs(math.sin(t * 3)) * 10
    D.circle(s, (230, 50, 50), _p(cx, cy, u, bx, by), int(26 * u))
    D.circle(s, (255, 255, 255), _p(cx, cy, u, bx + 8, by - 6), int(7 * u))
    D.circle(s, (20, 20, 20), _p(cx, cy, u, bx + 10, by - 5), int(3 * u))
    D.line(s, (30, 10, 10), _p(cx, cy, u, bx - 2, by - 16), _p(cx, cy, u, bx + 16, by - 8), int(4 * u))
    D.polygon(s, (255, 200, 40), [_p(cx, cy, u, bx + 20, by + 2), _p(cx, cy, u, bx + 36, by + 8),
                                  _p(cx, cy, u, bx + 20, by + 14)])
    D.circle(s, (110, 220, 90), _p(cx, cy, u, 44, 34), int(12 * u))
    D.circle(s, (255, 255, 255), _p(cx, cy, u, 41, 31), int(3 * u))
    D.circle(s, (255, 255, 255), _p(cx, cy, u, 48, 31), int(3 * u))


def breakout(s, cx, cy, u, t):
    cols = [(255, 80, 80), (255, 170, 50), (255, 230, 60), (80, 220, 120)]
    for r in range(4):
        for c in range(4):
            D.rect(s, cols[r], (cx - 46 * u + c * 24 * u, cy - 44 * u + r * 14 * u, 21 * u, 11 * u), border_radius=3)
    bx = math.sin(t * 3) * 30 * u
    D.circle(s, (255, 255, 255), (int(cx + bx), int(cy + 20 * u + abs(math.sin(t * 3)) * 6 * u)), int(6 * u))
    D.rect(s, (0, 200, 255), (cx - 28 * u + bx, cy + 40 * u, 56 * u, 9 * u), border_radius=4)


def copter(s, cx, cy, u, t):
    cy += math.sin(t * 4) * 3 * u
    D.ellipse(s, (255, 190, 0), (cx - 30 * u, cy - 18 * u, 60 * u, 40 * u))
    D.polygon(s, (255, 190, 0), [_p(cx, cy, u, -24, -4), _p(cx, cy, u, -56, -14), _p(cx, cy, u, -56, -2),
                                 _p(cx, cy, u, -24, 8)])
    D.ellipse(s, (130, 220, 255), (cx + 2 * u, cy - 12 * u, 24 * u, 20 * u))
    D.line(s, (210, 210, 220), _p(cx, cy, u, 0, -18), _p(cx, cy, u, 0, -28), int(3 * u))
    w = math.cos(t * 18) * 52 * u
    D.line(s, (230, 230, 240), (int(cx - w), int(cy - 28 * u)), (int(cx + w), int(cy - 28 * u)), int(4 * u))
    D.line(s, (200, 200, 210), _p(cx, cy, u, -20, 28), _p(cx, cy, u, 24, 28), int(3 * u))
    D.line(s, (200, 200, 210), _p(cx, cy, u, -10, 22), _p(cx, cy, u, -10, 28), int(3 * u))
    D.line(s, (200, 200, 210), _p(cx, cy, u, 14, 22), _p(cx, cy, u, 14, 28), int(3 * u))


def tank(s, cx, cy, u, t):
    cx += math.sin(t * 2) * 4 * u
    D.rect(s, (30, 40, 30), (cx - 40 * u, cy - 28 * u, 80 * u, 14 * u), border_radius=4)
    D.rect(s, (30, 40, 30), (cx - 40 * u, cy + 14 * u, 80 * u, 14 * u), border_radius=4)
    D.rect(s, (90, 150, 70), (cx - 34 * u, cy - 20 * u, 68 * u, 40 * u), border_radius=int(8 * u))
    D.rect(s, (60, 110, 50), (cx + 6 * u, cy - 5 * u, 52 * u, 10 * u), border_radius=3)
    D.circle(s, (110, 175, 85), (int(cx - 4 * u), int(cy)), int(15 * u))
    D.circle(s, (60, 110, 50), (int(cx - 4 * u), int(cy)), int(7 * u))
    if int(t * 3) % 2 == 0:
        D.circle(s, (255, 220, 80), _p(cx, cy, u, 64, 0), int(6 * u))


ICONS = {
    "flappy": flappy, "racing": racing, "shooter": shooter, "snake": snake, "pong": pong,
    "pacman": pacman, "angry": angry, "breakout": breakout, "copter": copter, "tank": tank,
}


def draw_icon(surf, key, cx, cy, size, t):
    """size = lebar kotak ikon dalam piksel (ikon asli ~100 unit)."""
    ICONS[key](surf, cx, cy, size / 100.0, t)
