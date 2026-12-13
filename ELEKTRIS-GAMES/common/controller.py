"""Kontroler: joystick USB (stick + D-pad) dengan cadangan keyboard untuk laptop."""
import os
import pygame

# Tombol joystick -> tombol keyboard (hanya dipakai sebagai cadangan/pengembangan)
KEY_BUTTONS = {
    0: (pygame.K_SPACE, pygame.K_z),   # A
    1: (pygame.K_x,),                  # B
    4: (pygame.K_q,),                  # LB
    5: (pygame.K_e,),                  # RB
    6: (pygame.K_BACKSPACE,),          # Select
    7: (pygame.K_RETURN,),             # Start
}
KEY_LEFT = (pygame.K_LEFT, pygame.K_a)
KEY_RIGHT = (pygame.K_RIGHT, pygame.K_d)
KEY_UP = (pygame.K_UP, pygame.K_w)
KEY_DOWN = (pygame.K_DOWN, pygame.K_s)

BTN_A, BTN_B, BTN_LB, BTN_RB, BTN_SELECT, BTN_START = 0, 1, 4, 5, 6, 7


def _back_buttons():
    """Tombol 'kembali ke menu'. Bisa diganti: ELEKTRIS_BACK_BTN=6,8"""
    raw = os.environ.get("ELEKTRIS_BACK_BTN", "")
    out = set()
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            out.add(int(part))
    return out or {BTN_SELECT}


BACK_BUTTONS = _back_buttons()


def _strongest(*values):
    """Ambil nilai dengan magnitudo terbesar."""
    return max(values, key=abs)


class Controller:
    def __init__(self):
        pygame.joystick.init()
        self.js = None
        self.name = "Tidak ada joystick (pakai keyboard)"
        self._tick = 0
        self._keys = None
        self._held = set()
        self._prev = set()
        self._pressed = set()
        self._event_pressed = set()
        self._try_open()
        # Snapshot awal: tombol yang masih ditahan saat game dimulai tidak dihitung "baru ditekan"
        self.update()
        self._pressed.clear()

    # ------------------------------------------------------------ koneksi
    def _try_open(self):
        try:
            if not pygame.joystick.get_init():
                pygame.joystick.init()
            if pygame.joystick.get_count() > 0:
                self.js = pygame.joystick.Joystick(0)
                self.name = self.js.get_name()
        except pygame.error:
            self.js = None

    def _drop(self):
        self.js = None
        self.name = "Tidak ada joystick (pakai keyboard)"

    def ensure_ready(self):
        """Deteksi joystick dicolok/dicabut tanpa membebani CPU."""
        self._tick += 1
        if self.js is not None:
            if self._tick % 60 == 0:
                try:
                    if pygame.joystick.get_count() == 0:
                        self._drop()
                except pygame.error:
                    self._drop()
        elif self._tick % 30 == 1:
            self._try_open()

    def available(self):
        return self.js is not None

    # ------------------------------------------------------------ input mentah
    def _key(self, keys):
        if self._keys is None:
            return False
        return any(self._keys[k] for k in keys)

    def _stick(self, index, deadzone):
        if not self.js:
            return 0.0
        try:
            if index >= self.js.get_numaxes():
                return 0.0
            v = self.js.get_axis(index)
            return 0.0 if abs(v) < deadzone else v
        except pygame.error:
            self._drop()
            return 0.0

    def _hat(self, which):
        if not self.js:
            return 0.0
        try:
            if self.js.get_numhats() > 0:
                x, y = self.js.get_hat(0)
                return float(x) if which == 0 else float(-y)
        except pygame.error:
            self._drop()
        return 0.0

    def axis(self, index, deadzone=0.15):
        return self._stick(index, deadzone)

    def axis_x(self, deadzone=0.15):
        key = float(self._key(KEY_RIGHT)) - float(self._key(KEY_LEFT))
        return _strongest(self._stick(0, deadzone), self._hat(0), key)

    def axis_y(self, deadzone=0.15):
        key = float(self._key(KEY_DOWN)) - float(self._key(KEY_UP))
        return _strongest(self._stick(1, deadzone), self._hat(1), key)

    def _joy_button(self, index):
        if not self.js:
            return False
        try:
            return index < self.js.get_numbuttons() and bool(self.js.get_button(index))
        except pygame.error:
            self._drop()
            return False

    def button(self, index):
        """True selama tombol DITAHAN."""
        return index in self._held

    def button_pressed(self, index):
        """True hanya pada frame saat tombol BARU ditekan."""
        return index in self._pressed

    # ------------------------------------------------------------ per frame
    def back_pressed(self):
        """True saat tombol Select (atau tombol di ELEKTRIS_BACK_BTN) baru ditekan."""
        return bool(BACK_BUTTONS & self._pressed)

    def handle_event(self, event):
        """Tangkap JOYBUTTONDOWN agar ketukan super cepat tidak terlewat,
        dan deteksi joystick yang dicolok/dicabut."""
        if event.type == pygame.JOYBUTTONDOWN:
            self._event_pressed.add(event.button)
        elif event.type == getattr(pygame, "JOYDEVICEADDED", -1):
            if self.js is None:
                self._try_open()
        elif event.type == getattr(pygame, "JOYDEVICEREMOVED", -1):
            if self.js is not None:
                try:
                    if pygame.joystick.get_count() == 0:
                        self._drop()
                except pygame.error:
                    self._drop()

    def update(self):
        """Panggil SEKALI per frame, setelah loop event."""
        self.ensure_ready()
        try:
            self._keys = pygame.key.get_pressed()
        except pygame.error:
            self._keys = None

        held = set()
        for idx in range(8):
            if self._joy_button(idx) or self._key(KEY_BUTTONS.get(idx, ())):
                held.add(idx)
        if self.js:
            try:
                for idx in range(self.js.get_numbuttons()):
                    if self._joy_button(idx):
                        held.add(idx)
            except pygame.error:
                self._drop()

        self._pressed = (held - self._prev) | self._event_pressed
        self._event_pressed = set()
        self._prev = held
        self._held = held
