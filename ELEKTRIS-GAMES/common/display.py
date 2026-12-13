"""Pengaturan layar: satu jendela dipakai bersama oleh menu dan semua game.

- Fullscreen + SCALED (otomatis menyesuaikan monitor / TV / Raspberry Pi).
- Jika mode itu gagal (driver lama, desktop remote), otomatis pindah ke jendela.
- Jalankan dengan `--windowed` (atau ELEKTRIS_WINDOWED=1) untuk mode jendela.
- Tombol F11 mengganti layar penuh <-> jendela kapan saja.
"""
import os
import sys

# Joystick tetap terbaca walau jendela tidak sedang fokus (penting di Raspberry Pi)
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
os.environ.setdefault("SDL_HINT_RENDER_VSYNC", "1")

import pygame  # noqa: E402

from . import ui  # noqa: E402

FPS = 60
_fullscreen = True


def wants_windowed():
    return ("--windowed" in sys.argv or "-w" in sys.argv
            or os.environ.get("ELEKTRIS_WINDOWED", "") == "1")


def _create(fullscreen):
    base = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0)
    attempts = [(base, {"vsync": 1}), (base, {}), (0, {})]
    last = None
    for flags, kw in attempts:
        try:
            screen = pygame.display.set_mode((ui.WIDTH, ui.HEIGHT), flags, **kw)
            pygame.mouse.set_visible(not fullscreen)
            return screen
        except (pygame.error, TypeError) as exc:  # driver tidak mendukung -> coba yang lebih sederhana
            last = exc
    raise last


def get_screen():
    """Kembalikan Surface layar; dibuat sekali, lalu dipakai ulang."""
    global _fullscreen
    surf = pygame.display.get_surface() if pygame.display.get_init() else None
    if surf is not None:
        return surf
    if not pygame.get_init():
        pygame.init()
    _fullscreen = not wants_windowed()
    screen = _create(_fullscreen)
    pygame.display.set_caption("Elektris Games")
    return screen


def toggle_fullscreen():
    global _fullscreen
    _fullscreen = not _fullscreen
    try:
        pygame.display.toggle_fullscreen()
        pygame.mouse.set_visible(not _fullscreen)
    except pygame.error:
        _create(_fullscreen)
