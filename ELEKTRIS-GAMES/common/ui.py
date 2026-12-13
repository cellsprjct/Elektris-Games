"""Komponen UI bersama: ukuran layar, font, teks ber-cache, header & footer."""
import os
import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ASSETS = os.path.join(ROOT, "assets")

# Resolusi internal 16:9 (1280x720). Pygame men-scale ke layar penuh (SCALED),
# jadi tampil proporsional di monitor 720p, 1080p, 4K maupun TV Raspberry Pi.
HEADER_HEIGHT = 60
FOOTER_HEIGHT = 30
GAME_W, GAME_H = 1280, 630
WIDTH = GAME_W
HEIGHT = HEADER_HEIGHT + GAME_H + FOOTER_HEIGHT
GAME_RECT = pygame.Rect(0, HEADER_HEIGHT, GAME_W, GAME_H)

APP_NAME = "ELEKTRIS GAMES"
COPYRIGHT_AUTHOR = "Creative by cellskyprjct"

# Palet warna (diambil dari logo: biru tua + emas)
NAVY = (10, 15, 38)
NAVY_2 = (18, 28, 68)
BLUE = (31, 63, 165)
GOLD = (255, 200, 40)
CYAN = (0, 210, 255)
WHITE = (240, 244, 255)
DIM = (140, 150, 185)
RED = (255, 85, 85)
GREEN = (90, 235, 130)

HEADER_BG = (12, 16, 36)
HEADER_LINE = (60, 80, 150)

# ----------------------------------------------------------------- font
_font_cache = {}
_text_cache = {}


def get_font(size, bold=False):
    """Font bawaan pygame (sudah ikut terpasang): cepat dan sama di semua OS.

    `size` ~ tinggi baris dalam piksel.
    """
    key = int(size)
    f = _font_cache.get(key)
    if f is None:
        if not pygame.font.get_init():
            pygame.font.init()
        f = pygame.font.Font(None, int(size * 1.4))
        _font_cache[key] = f
    return f


def text_surf(text, size, color):
    key = (text, size, color)
    s = _text_cache.get(key)
    if s is None:
        if len(_text_cache) > 600:
            _text_cache.clear()
        s = get_font(size).render(str(text), True, color)
        _text_cache[key] = s
    return s


def draw_text(surf, text, size, color, pos, anchor="center", shadow=(0, 0, 0), off=2):
    """Gambar teks (di-cache). Mengembalikan Rect hasilnya."""
    s = text_surf(text, size, color)
    r = s.get_rect()
    setattr(r, anchor, (int(pos[0]), int(pos[1])))
    if shadow is not None:
        surf.blit(text_surf(text, size, shadow), (r.x + off, r.y + off))
    surf.blit(s, r)
    return r


def wrap_text(text, size, max_w):
    words, lines, cur = text.split(), [], ""
    f = get_font(size)
    for w in words:
        test = (cur + " " + w).strip()
        if f.size(test)[0] <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------------- logo
_logo_cache = {}


def _find_logo():
    if not os.path.isdir(_ASSETS):
        return None
    for name in sorted(os.listdir(_ASSETS)):
        base, ext = os.path.splitext(name)
        if base.lower() == "logo" and ext.lower() in (".png", ".jpg", ".jpeg", ".bmp"):
            return os.path.join(_ASSETS, name)
    return None


def load_logo(max_height=40):
    if max_height in _logo_cache:
        return _logo_cache[max_height] or None
    path = _find_logo()
    img = None
    if path:
        try:
            img = pygame.image.load(path)
            img = img.convert_alpha() if pygame.display.get_surface() else img
            w, h = img.get_size()
            if h != max_height:
                scale = max_height / h
                img = pygame.transform.smoothscale(img, (max(1, int(w * scale)), max_height))
        except (pygame.error, FileNotFoundError):
            img = None
    _logo_cache[max_height] = img if img else False
    return img


# ----------------------------------------------------------------- header/footer
_frame_cache = {}


def _build_header():
    surf = pygame.Surface((WIDTH, HEADER_HEIGHT))
    for y in range(HEADER_HEIGHT):
        t = y / (HEADER_HEIGHT - 1)
        c = (int(18 + (8 - 18) * t), int(26 + (12 - 26) * t), int(62 + (28 - 62) * t))
        pygame.draw.line(surf, c, (0, y), (WIDTH, y))
    pygame.draw.line(surf, HEADER_LINE, (0, HEADER_HEIGHT - 2), (WIDTH, HEADER_HEIGHT - 2), 2)
    pygame.draw.line(surf, GOLD, (0, HEADER_HEIGHT - 1), (WIDTH, HEADER_HEIGHT - 1), 1)

    x = 14
    logo = load_logo(HEADER_HEIGHT - 8)
    if logo:
        r = logo.get_rect(midleft=(x, HEADER_HEIGHT // 2))
        surf.blit(logo, r)
        x = r.right + 12
    r = draw_text(surf, "ELEKTRIS", 30, GOLD, (x, HEADER_HEIGHT // 2), "midleft", shadow=(0, 0, 0))
    draw_text(surf, "GAMES", 30, WHITE, (r.right + 10, HEADER_HEIGHT // 2), "midleft", shadow=(0, 0, 0))
    draw_text(surf, "Stick: gerak   A: aksi   Start: jeda   Select / ESC: menu", 18, DIM,
              (WIDTH - 16, HEADER_HEIGHT // 2), "midright", shadow=None)
    return surf


def _build_footer():
    surf = pygame.Surface((WIDTH, FOOTER_HEIGHT))
    surf.fill(HEADER_BG)
    pygame.draw.line(surf, HEADER_LINE, (0, 0), (WIDTH, 0), 2)
    draw_text(surf, COPYRIGHT_AUTHOR, 18, CYAN, (WIDTH // 2, FOOTER_HEIGHT // 2 + 1), "center", shadow=None)
    draw_text(surf, "F11: layar penuh / jendela", 15, DIM, (WIDTH - 14, FOOTER_HEIGHT // 2 + 1),
              "midright", shadow=None)
    return surf


def draw_frame(screen):
    """Gambar header + footer. Panggil setelah area game digambar."""
    h = _frame_cache.get("header")
    if h is None:
        h = _frame_cache["header"] = _build_header()
        _frame_cache["footer"] = _build_footer()
    screen.blit(h, (0, 0))
    screen.blit(_frame_cache["footer"], (0, HEIGHT - FOOTER_HEIGHT))


def draw_header(screen):
    draw_frame(screen)


def draw_footer(screen):
    draw_frame(screen)
