"""Efek visual ringan: gradasi, glow, partikel, teks melayang, bintang, panel, HUD.

Semua hal berat (gradasi, glow, panel) dibuat SEKALI lalu di-cache supaya tetap
lancar di Raspberry Pi. Kualitas turun otomatis jika FPS terlalu rendah.
"""
import math
import random

import pygame

from . import ui

QUALITY = 2  # 2 = penuh, 1 = hemat (partikel & glow dikurangi)


def set_quality(q):
    global QUALITY
    QUALITY = q


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    t = clamp(t, 0.0, 1.0)
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def ease_out(t):
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 3


def shade(c, f):
    """f<1 menggelapkan, f>1 mencerahkan."""
    return (int(clamp(c[0] * f, 0, 255)), int(clamp(c[1] * f, 0, 255)), int(clamp(c[2] * f, 0, 255)))


def _conv(s):
    return s.convert() if pygame.display.get_surface() else s


def _conv_a(s):
    return s.convert_alpha() if pygame.display.get_surface() else s


# ----------------------------------------------------------------- gradasi / panel
_grad_cache = {}


def vgradient(w, h, top, bottom):
    key = (w, h, top, bottom)
    s = _grad_cache.get(key)
    if s is None:
        s = pygame.Surface((w, h))
        for y in range(h):
            pygame.draw.line(s, lerp_color(top, bottom, y / max(1, h - 1)), (0, y), (w, y))
        s = _grad_cache[key] = _conv(s)
    return s


_panel_cache = {}


def panel(w, h, fill, border=None, radius=14, border_w=2):
    key = (w, h, fill, border, radius, border_w)
    s = _panel_cache.get(key)
    if s is None:
        if len(_panel_cache) > 120:
            _panel_cache.clear()
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(s, fill, (0, 0, w, h), border_radius=radius)
        if border:
            pygame.draw.rect(s, border, (0, 0, w, h), border_w, border_radius=radius)
        s = _panel_cache[key] = _conv_a(s)
    return s


def draw_panel(surf, rect, fill, border=None, radius=14, border_w=2):
    rect = pygame.Rect(rect)
    surf.blit(panel(rect.w, rect.h, fill, border, radius, border_w), rect.topleft)


_dim_cache = {}


def dim(surf, alpha, color=(0, 0, 0)):
    """Gelapkan seluruh surface (alpha 0-255)."""
    w, h = surf.get_size()
    s = _dim_cache.get((w, h, color))
    if s is None:
        s = pygame.Surface((w, h))
        s.fill(color)
        s = _dim_cache[(w, h, color)] = _conv(s)
    s.set_alpha(int(clamp(alpha, 0, 255)))
    surf.blit(s, (0, 0))


_glow_cache = {}


def glow(radius, color, strength=1.0):
    key = (radius, color, strength)
    s = _glow_cache.get(key)
    if s is None:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        steps = min(radius, 12)
        for i in range(steps, 0, -1):
            f = i / steps
            a = int(255 * strength * 0.55 * (1 - f) ** 2)
            pygame.draw.circle(s, (color[0], color[1], color[2], a), (radius, radius), max(1, int(radius * f)))
        s = _glow_cache[key] = _conv_a(s)
    return s


def draw_glow(surf, pos, radius, color, strength=1.0):
    if QUALITY < 2:
        return
    g = glow(int(radius), color, strength)
    surf.blit(g, (int(pos[0]) - int(radius), int(pos[1]) - int(radius)))


def hud_stat(surf, x, y, label, value, accent=ui.CYAN, anchor="topleft", w=170):
    """Kotak HUD kecil: label redup + nilai besar."""
    r = pygame.Rect(0, 0, w, 62)
    setattr(r, anchor, (x, y))
    draw_panel(surf, r, (8, 12, 32, 170), accent, 12, 2)
    ui.draw_text(surf, label, 16, ui.DIM, (r.x + 14, r.y + 8), "topleft", shadow=None)
    ui.draw_text(surf, str(value), 32, ui.WHITE, (r.x + 14, r.y + 24), "topleft")
    return r


def draw_bar(surf, rect, frac, color, bg=(20, 26, 52), border=None):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, bg, rect, border_radius=rect.h // 2)
    fw = int(rect.w * clamp(frac, 0, 1))
    if fw > 0:
        pygame.draw.rect(surf, color, (rect.x, rect.y, max(fw, rect.h // 2), rect.h), border_radius=rect.h // 2)
    if border:
        pygame.draw.rect(surf, border, rect, 2, border_radius=rect.h // 2)


# ----------------------------------------------------------------- partikel
class Particles:
    def __init__(self):
        self.items = []

    def clear(self):
        self.items = []

    def burst(self, x, y, n, color, speed=220, life=0.6, size=5, gravity=300, angle=None, spread=math.tau):
        if QUALITY < 2:
            n = max(1, n // 3)
        cap = 260 if QUALITY >= 2 else 90
        n = min(n, max(0, cap - len(self.items)))
        for _ in range(n):
            a = (random.uniform(0, math.tau) if angle is None
                 else angle + random.uniform(-spread / 2, spread / 2))
            sp = speed * random.uniform(0.3, 1.0)
            col = random.choice(color) if isinstance(color, list) else color
            lf = life * random.uniform(0.6, 1.0)
            self.items.append([x, y, math.cos(a) * sp, math.sin(a) * sp, lf, lf,
                               size * random.uniform(0.6, 1.2), col, gravity])

    def update(self, dt):
        keep = []
        for p in self.items:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[2] *= (1 - 1.2 * dt)
            p[3] = p[3] * (1 - 1.2 * dt) + p[8] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            keep.append(p)
        self.items = keep

    def draw(self, surf):
        for x, y, _, _, life, mx, size, col, _ in self.items:
            r = int(size * life / mx)
            if r >= 1:
                pygame.draw.circle(surf, col, (int(x), int(y)), r)


class FloatTexts:
    """Teks melayang naik lalu memudar (+10, COMBO, dll)."""

    def __init__(self):
        self.items = []

    def clear(self):
        self.items = []

    def add(self, x, y, text, color=ui.GOLD, size=30, life=0.9):
        s = ui.get_font(size).render(str(text), True, color)
        sh = ui.get_font(size).render(str(text), True, (0, 0, 0))
        self.items.append([x, y, life, life, s, sh])

    def update(self, dt):
        for it in self.items:
            it[2] -= dt
            it[1] -= 55 * dt
        self.items = [it for it in self.items if it[2] > 0]

    def draw(self, surf):
        for x, y, life, mx, s, sh in self.items:
            a = int(255 * clamp(life / (mx * 0.6), 0, 1))
            s.set_alpha(a)
            sh.set_alpha(a)
            r = s.get_rect(center=(int(x), int(y)))
            surf.blit(sh, (r.x + 2, r.y + 2))
            surf.blit(s, r)


class Stars:
    """Bintang berkelap-kelip yang bergerak (latar belakang)."""

    def __init__(self, n, w, h, speed=(8, 40), seed=1):
        rnd = random.Random(seed)
        self.w, self.h = w, h
        self.s = [[rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(*speed), rnd.choice((1, 1, 2, 2, 3)),
                   rnd.uniform(0, 6.28)] for _ in range(n if QUALITY >= 2 else n // 2)]

    def update(self, dt, dx=-1, dy=0):
        for s in self.s:
            s[0] = (s[0] + dx * s[2] * dt) % self.w
            s[1] = (s[1] + dy * s[2] * dt) % self.h
            s[4] += dt * 3

    def draw(self, surf, color=(200, 215, 255)):
        for x, y, sp, sz, ph in self.s:
            k = 0.55 + 0.45 * math.sin(ph)
            c = (int(color[0] * k), int(color[1] * k), int(color[2] * k))
            if sz == 1:
                surf.set_at((int(x), int(y)), c)
            else:
                pygame.draw.circle(surf, c, (int(x), int(y)), sz - 1)


def closest_on_rect(px, py, rect):
    return clamp(px, rect.left, rect.right), clamp(py, rect.top, rect.bottom)


def circle_hits_rect(cx, cy, r, rect):
    qx, qy = closest_on_rect(cx, cy, rect)
    return (cx - qx) ** 2 + (cy - qy) ** 2 < r * r
