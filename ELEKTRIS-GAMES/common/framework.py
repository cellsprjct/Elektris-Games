"""Kerangka game: loop utama, hitung mundur, jeda, layar GAME OVER, skor tertinggi.

Setiap game cukup membuat subclass BaseGame dan mengisi:
    on_reset()          -> siapkan state awal
    step(dt, ctl)       -> logika saat bermain
    idle(dt)            -> animasi saat hitung mundur / game over (opsional)
    render(surf)        -> gambar dunia game (surf = kanvas GAME_W x GAME_H)
    hud(surf)           -> gambar skor dll di atas efek (opsional)
Lalu panggil `run(NamaClass)` dari fungsi main().
"""
import math
import random

import pygame

from . import display, gfx, scores, ui
from .controller import BTN_A, BTN_START, Controller


class BaseGame:
    KEY = "game"
    TITLE = "Game"
    HELP = ""
    ACCENT = ui.CYAN
    INTRO = 1.8          # detik hitung mundur 3-2-1 (0 = tanpa)
    RESTART_DELAY = 0.8  # cegah restart tidak sengaja saat menekan A berkali-kali

    def __init__(self):
        self.best = scores.get(self.KEY)
        self.fx = gfx.Particles()
        self.floats = gfx.FloatTexts()
        self.t = 0.0
        self.shake = 0.0
        self.reset()

    # ------------------------------------------------------------ hook
    def on_reset(self):
        pass

    def step(self, dt, ctl):
        pass

    def idle(self, dt):
        pass

    def render(self, surf):
        pass

    def hud(self, surf):
        pass

    # ------------------------------------------------------------ siklus
    def reset(self):
        self.over = False
        self.over_t = 0.0
        self.over_title = "GAME OVER"
        self.over_sub = ""
        self.over_color = ui.RED
        self.score = 0
        self.intro = self.INTRO
        self.new_record = False
        self.fx.clear()
        self.floats.clear()
        self.on_reset()

    @property
    def playing(self):
        return not self.over and self.intro <= 0

    def lose(self, title="GAME OVER", sub="", color=ui.RED, shake=0.4):
        if self.over:
            return
        self.over = True
        self.over_t = 0.0
        self.over_title, self.over_sub, self.over_color = title, sub, color
        self.shake = max(self.shake, shake)
        self.new_record = scores.submit(self.KEY, self.score) and self.score > 0
        self.best = max(self.best, self.score)

    def win(self, title="KAMU MENANG!", sub=""):
        self.lose(title, sub, ui.GREEN, 0.0)

    def update(self, dt, ctl):
        self.t += dt
        self.fx.update(dt)
        self.floats.update(dt)
        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt)
        if self.over:
            self.over_t += dt
            self.idle(dt)
            if self.over_t > self.RESTART_DELAY and (ctl.button_pressed(BTN_A) or ctl.button_pressed(BTN_START)):
                self.reset()
        elif self.intro > 0:
            self.intro -= dt
            self.idle(dt)
        else:
            self.step(dt, ctl)

    def shake_offset(self):
        if self.shake <= 0:
            return 0, 0
        a = int(min(10, self.shake * 28)) + 1
        return random.randint(-a, a), random.randint(-a, a)

    # ------------------------------------------------------------ gambar
    def draw(self, surf):
        self.render(surf)
        self.fx.draw(surf)
        self.floats.draw(surf)
        self.hud(surf)
        if self.intro > 0:
            self._draw_intro(surf)
        if self.over:
            self._draw_over(surf)

    def _draw_intro(self, surf):
        gfx.dim(surf, 110)
        cx, cy = ui.GAME_W // 2, ui.GAME_H // 2
        ui.draw_text(surf, self.TITLE.upper(), 44, self.ACCENT, (cx, cy - 120))
        if self.HELP:
            ui.draw_text(surf, self.HELP, 24, ui.WHITE, (cx, cy + 105), shadow=(0, 0, 0))
        seg = self.INTRO / 3.0
        n = int(self.intro / seg) + 1
        frac = 1 - ((self.intro % seg) / seg)  # 0 -> 1 di setiap angka
        size = int(120 + 50 * (1 - gfx.ease_out(frac))) // 6 * 6
        ui.draw_text(surf, str(min(n, 3)), size, ui.GOLD, (cx, cy - 10), off=4)

    def _draw_over(self, surf):
        gfx.dim(surf, min(170, int(self.over_t * 500)))
        k = gfx.ease_out(self.over_t / 0.45)
        cx, cy = ui.GAME_W // 2, ui.GAME_H // 2
        oy = int((1 - k) * -90)
        w, h = 640, 330
        r = pygame.Rect(0, 0, w, h)
        r.center = (cx, cy + oy)
        gfx.draw_panel(surf, r, (8, 12, 34, 235), self.over_color, 22, 3)
        pulse = 1.0 + 0.04 * math.sin(self.t * 6)
        ui.draw_text(surf, self.over_title, int(70 * pulse) // 2 * 2, self.over_color, (cx, r.y + 62), off=3)
        if self.over_sub:
            ui.draw_text(surf, self.over_sub, 26, ui.WHITE, (cx, r.y + 118), shadow=(0, 0, 0))
        ui.draw_text(surf, "Skor", 20, ui.DIM, (cx - 110, r.y + 160), shadow=None)
        ui.draw_text(surf, str(self.score), 54, ui.WHITE, (cx - 110, r.y + 198))
        ui.draw_text(surf, "Terbaik", 20, ui.DIM, (cx + 110, r.y + 160), shadow=None)
        ui.draw_text(surf, str(self.best), 54, ui.GOLD, (cx + 110, r.y + 198))
        if self.new_record and int(self.t * 3) % 2 == 0:
            ui.draw_text(surf, "REKOR BARU!", 28, ui.GREEN, (cx, r.y + 246))
        if self.over_t > self.RESTART_DELAY and int(self.t * 2) % 2 == 0:
            ui.draw_text(surf, "Tekan A: main lagi     Select: menu", 24, ui.WHITE, (cx, r.y + 292))


def _draw_pause(surf, t):
    gfx.dim(surf, 150)
    cx, cy = ui.GAME_W // 2, ui.GAME_H // 2
    r = pygame.Rect(0, 0, 520, 230)
    r.center = (cx, cy)
    gfx.draw_panel(surf, r, (8, 12, 34, 235), ui.CYAN, 22, 3)
    ui.draw_text(surf, "JEDA", 80, ui.CYAN, (cx, r.y + 70), off=3)
    ui.draw_text(surf, "Start / P: lanjut", 26, ui.WHITE, (cx, r.y + 135))
    ui.draw_text(surf, "Select / ESC: kembali ke menu", 22, ui.DIM, (cx, r.y + 175), shadow=None)


def run(game_cls):
    """Jalankan satu game. Mengembalikan "menu" atau "quit"."""
    screen = display.get_screen()
    pygame.display.set_caption("Elektris Games - " + game_cls.TITLE)
    clock = pygame.time.Clock()
    ctl = Controller()
    game = game_cls()
    canvas = pygame.Surface((ui.GAME_W, ui.GAME_H))
    canvas = canvas.convert()
    paused = False
    fade = 0.3
    slow = 0.0
    frames = 0

    while True:
        ms = clock.tick(display.FPS)
        dt = min(ms / 1000.0, 1 / 30)
        frames += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "menu"
                if event.key == pygame.K_F11:
                    display.toggle_fullscreen()
                elif event.key == pygame.K_p and game.playing:
                    paused = not paused
            ctl.handle_event(event)
        ctl.update()
        if ctl.back_pressed():
            return "menu"
        if ctl.button_pressed(BTN_START) and game.playing:
            paused = not paused

        if not paused:
            game.update(dt, ctl)

        # Turunkan kualitas efek otomatis bila perangkat (mis. Pi lama) terasa berat
        if frames > 90 and gfx.QUALITY > 1:
            slow = slow + dt if ms > 26 else max(0.0, slow - dt)
            if slow > 3.0:
                gfx.set_quality(1)

        game.draw(canvas)
        if paused:
            _draw_pause(canvas, game.t)
        if fade > 0:
            fade -= dt
            gfx.dim(canvas, 255 * fade / 0.3)

        ox, oy = game.shake_offset()
        if ox or oy:
            screen.fill(ui.NAVY)
        screen.blit(canvas, (ox, ui.HEADER_HEIGHT + oy))
        ui.draw_frame(screen)
        pygame.display.flip()
