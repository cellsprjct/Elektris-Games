"""Menu utama ELEKTRIS GAMES: grid 5x2 kartu game, dikendalikan joystick atau keyboard.

Jalankan:  python launcher.py              (layar penuh)
           python launcher.py --windowed   (mode jendela, untuk monitor biasa / debugging)
"""
import importlib
import math
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

from common import display, gfx, icons, scores, ui  # noqa: E402
from common.controller import BTN_A, BTN_START, Controller  # noqa: E402

FPS = display.FPS

# (kunci skor, judul, modul, deskripsi, ikon, warna aksen)
MENU_ITEMS = [
    ("flappy", "Flappy Bird", "game1_flappy.main", "Terbang melewati pipa tanpa menabrak.", "flappy", (255, 205, 50)),
    ("racing", "Balapan Lawan AI", "game2_racing.main", "Salip mobil lawan dan jangan sampai tabrakan.", "racing", (0, 200, 255)),
    ("shooter", "Tembak Sasaran", "game3_shooter.main", "Bidik dan tembak target secepat mungkin.", "shooter", (255, 90, 90)),
    ("snake", "Ular Lapar", "game4_snake.main", "Makan buah, hindari batu dan ekormu sendiri.", "snake", (80, 235, 130)),
    ("pong", "Pong Klasik", "game5_pong.main", "Pantulkan bola dan kalahkan AI.", "pong", (0, 255, 200)),
    ("pacman", "Labirin Hantu", "game6_pacman.main", "Makan semua titik, hindari para hantu.", "pacman", (255, 225, 40)),
    ("angry", "Angry Birds 2D", "game7_angry.main", "Tarik ketapel dan hancurkan para babi.", "angry", (240, 80, 70)),
    ("breakout", "Bola Memantul", "game8_breakout.main", "Hancurkan semua bata dengan bola.", "breakout", (255, 150, 60)),
    ("copter", "Helikopter Gua", "game9_copter.main", "Terbang menembus gua yang sempit.", "copter", (255, 190, 0)),
    ("tank", "Pertarungan Tank", "game10_tank.main", "Hancurkan tank musuh di arena.", "tank", (130, 210, 100)),
]

COLS, ROWS = 5, 2
CARD_W, CARD_H = 224, 198
GAP_X, GAP_Y = 24, 22
GRID_X = (ui.GAME_W - (COLS * CARD_W + (COLS - 1) * GAP_X)) // 2
GRID_Y = 100
BAR = pygame.Rect(32, 538, ui.GAME_W - 64, 74)


def run_selected(module_name):
    mod = importlib.import_module(module_name)
    return mod.main()


def fit_text(text, max_w, start=26, minimum=17):
    size = start
    while size > minimum and ui.get_font(size).size(text)[0] > max_w:
        size -= 1
    return size


def build_background():
    bg = gfx.vgradient(ui.GAME_W, ui.GAME_H, (14, 22, 58), (6, 8, 22)).copy()
    # garis diagonal halus
    for x in range(-ui.GAME_H, ui.GAME_W, 64):
        pygame.draw.line(bg, (18, 28, 66), (x, ui.GAME_H), (x + ui.GAME_H, 0), 1)
    # sirkuit dekoratif di kiri/kanan atas
    for side in (0, 1):
        bx = 20 if side == 0 else ui.GAME_W - 20
        d = 1 if side == 0 else -1
        for i in range(5):
            y = 14 + i * 16
            ln = 60 + (i * 37) % 90
            pygame.draw.line(bg, (28, 46, 100), (bx, y), (bx + ln * d, y), 2)
            pygame.draw.circle(bg, (40, 70, 140), (bx + ln * d, y), 4)
    bg.blit(gfx.glow(260, (30, 70, 200), 0.8), (-120, 300))
    bg.blit(gfx.glow(220, (255, 190, 40), 0.5), (ui.GAME_W - 300, -60))
    return bg


def draw_card(surf, i, item, rect, k, t, selected, best):
    key, title, _, _, icon, accent = item
    r = rect.inflate(int(18 * k), int(18 * k))
    r.center = rect.center
    if selected:
        pulse = 0.65 + 0.35 * math.sin(t * 5)
        gfx.draw_glow(surf, r.center, 150, accent, 0.6 * pulse + 0.3)
        gfx.draw_panel(surf, r, (24, 38, 90, 245), accent, 16, 4)
    else:
        gfx.draw_panel(surf, r, (14, 22, 56, 225), (50, 70, 140), 16, 2)

    # lingkaran aksen di belakang ikon
    cx, cy = r.centerx, r.y + int(r.h * 0.42)
    pygame.draw.circle(surf, gfx.shade(accent, 0.22 if not selected else 0.38), (cx, cy), int(r.w * 0.30))
    icons.draw_icon(surf, icon, cx, cy, r.w * (0.52 + 0.06 * k), t if selected else 0.0)

    # lencana nomor
    pygame.draw.circle(surf, accent if selected else (40, 56, 120), (r.x + 26, r.y + 26), 17)
    ui.draw_text(surf, str(i + 1), 24, (10, 14, 34) if selected else ui.WHITE, (r.x + 26, r.y + 27), shadow=None)

    # skor terbaik (pojok kanan atas)
    if best > 0:
        ui.draw_text(surf, f"{best}", 17, ui.GOLD, (r.right - 12, r.y + 18), "midright", shadow=None)

    # judul
    size = fit_text(title, r.w - 20)
    ui.draw_text(surf, title, size, ui.WHITE if selected else (205, 214, 240), (r.centerx, r.bottom - 28))


def draw_info_bar(surf, item, idx, best, t, controller, err):
    key, title, _, desc, _, accent = item
    gfx.draw_panel(surf, BAR, (10, 16, 42, 235), accent, 18, 3)
    pygame.draw.rect(surf, accent, (BAR.x + 14, BAR.y + 14, 6, BAR.h - 28), border_radius=3)
    ui.draw_text(surf, f"{idx + 1}. {title}", 32, accent, (BAR.x + 36, BAR.y + 24), "midleft")
    if err:
        ui.draw_text(surf, err[:95], 20, ui.RED, (BAR.x + 36, BAR.y + 52), "midleft", shadow=None)
    else:
        ui.draw_text(surf, desc, 22, ui.WHITE, (BAR.x + 36, BAR.y + 52), "midleft", shadow=None)
    ui.draw_text(surf, "TERBAIK", 15, ui.DIM, (BAR.right - 300, BAR.y + 20), "midright", shadow=None)
    ui.draw_text(surf, str(best), 32, ui.GOLD, (BAR.right - 300, BAR.y + 48), "midright")
    blink = 0.75 + 0.25 * math.sin(t * 6)
    pill = pygame.Rect(0, 0, 200, 44)
    pill.midright = (BAR.right - 18, BAR.centery)
    gfx.draw_panel(surf, pill, gfx.shade(accent, 0.5 + 0.2 * blink) + (255,), accent, 22, 2)
    ui.draw_text(surf, "A / Start: MAIN", 22, ui.WHITE, pill.center)


def main():
    pygame.init()
    screen = display.get_screen()
    pygame.display.set_caption("Elektris Games - Menu")
    clock = pygame.time.Clock()
    controller = Controller()
    print("Kontroler:", controller.name)

    canvas = pygame.Surface((ui.GAME_W, ui.GAME_H)).convert()
    bg = build_background()
    stars = gfx.Stars(70, ui.GAME_W, ui.GAME_H, speed=(6, 26), seed=7)

    selected = 0
    prev_x = prev_y = 0.0
    anim = [0.0] * len(MENU_ITEMS)
    error_msg = ""
    launch = -1.0
    fade_in = 0.4
    t = 0.0
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 1 / 30)
        t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_F11:
                    display.toggle_fullscreen()
            controller.handle_event(event)
        controller.update()

        # ---- navigasi grid 5x2
        ax = controller.axis_x(deadzone=0.5)
        ay = controller.axis_y(deadzone=0.5)
        if launch < 0:
            col, row = selected % COLS, selected // COLS
            if ax > 0.5 and prev_x <= 0.5:
                col = (col + 1) % COLS
            elif ax < -0.5 and prev_x >= -0.5:
                col = (col - 1) % COLS
            if (ay > 0.5 and prev_y <= 0.5) or (ay < -0.5 and prev_y >= -0.5):
                row = (row + 1) % ROWS
            selected = row * COLS + col
        prev_x, prev_y = ax, ay

        if launch < 0 and (controller.button_pressed(BTN_A) or controller.button_pressed(BTN_START)):
            launch = 0.0
            error_msg = ""
        if launch >= 0:
            launch += dt
            if launch >= 0.22:
                launch = -1.0
                try:
                    result = run_selected(MENU_ITEMS[selected][2])
                except Exception as exc:  # game rusak tidak boleh menutup menu
                    traceback.print_exc()
                    result = "menu"
                    error_msg = f"Gagal memuat game: {exc}"
                if result == "quit":
                    break
                screen = display.get_screen()
                pygame.display.set_caption("Elektris Games - Menu")
                pygame.event.clear()
                controller = Controller()
                prev_x = prev_y = 0.0
                fade_in = 0.3
                clock.tick()  # buang waktu lama saat bermain agar dt tidak melonjak
                continue

        # ---- animasi
        stars.update(dt, -1, 0)
        for i in range(len(anim)):
            target = 1.0 if i == selected else 0.0
            anim[i] += (target - anim[i]) * min(1.0, dt * 14)

        # ---- gambar
        canvas.blit(bg, (0, 0))
        stars.draw(canvas)

        ui.draw_text(canvas, "PILIH GAME", 58, ui.GOLD, (ui.GAME_W // 2, 40), off=3)
        w = 120 + int(40 * math.sin(t * 2.5))
        pygame.draw.line(canvas, ui.GOLD, (ui.GAME_W // 2 - w, 72), (ui.GAME_W // 2 + w, 72), 3)
        if not controller.available():
            pill = pygame.Rect(0, 0, 400, 30)
            pill.midright = (ui.GAME_W - 32, 38)
            gfx.draw_panel(canvas, pill, (60, 40, 0, 220), (255, 200, 0), 15, 2)
            ui.draw_text(canvas, "Joystick tidak terdeteksi - pakai keyboard", 18, (255, 215, 90),
                         pill.center, shadow=None)

        # kartu yang dipilih digambar terakhir agar menimpa tetangganya
        order = [i for i in range(len(MENU_ITEMS)) if i != selected] + [selected]
        for i in order:
            c, r = i % COLS, i // COLS
            rect = pygame.Rect(GRID_X + c * (CARD_W + GAP_X), GRID_Y + r * (CARD_H + GAP_Y), CARD_W, CARD_H)
            rect.y -= int(6 * anim[i])
            draw_card(canvas, i, MENU_ITEMS[i], rect, anim[i], t, i == selected, scores.get(MENU_ITEMS[i][0]))

        draw_info_bar(canvas, MENU_ITEMS[selected], selected, scores.get(MENU_ITEMS[selected][0]), t,
                      controller, error_msg)

        if fade_in > 0:
            fade_in -= dt
            gfx.dim(canvas, 255 * fade_in / 0.4)
        if launch >= 0:
            gfx.dim(canvas, 255 * min(1.0, launch / 0.22))

        screen.blit(canvas, (0, ui.HEADER_HEIGHT))
        ui.draw_frame(screen)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
