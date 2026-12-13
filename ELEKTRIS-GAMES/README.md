# ELEKTRIS GAMES

Kumpulan 10 game arcade untuk Raspberry Pi (joystick USB) dan PC/laptop (keyboard).
Tampilan 16:9 (1280x720) yang otomatis menyesuaikan monitor 720p / 1080p / 4K / TV.

## Daftar game
1. **Flappy Bird** - lewati pipa; setelah skor 7 pipa mulai bergerak.
2. **Balapan Lawan AI** - salip mobil, nitro (A), rem (B), bonus "nyaris".
3. **Tembak Sasaran** - 30 detik, target mengecil, combo, bullseye, target emas.
4. **Ular Lapar** - makan apel, bintang bonus, hindari batu & ekor sendiri.
5. **Pong Klasik** - lawan AI, pertama 7 poin menang.
6. **Labirin Hantu** - 4 hantu berkarakter beda, power pellet, 3 nyawa, banyak level.
7. **Angry Birds 2D** - tarik ketapel dengan stick, A untuk melepas; 3 level, ada angin.
8. **Bola Memantul** - bata 2 lapis, power-up (lebar, bola x3, lambat, +nyawa).
9. **Helikopter Gua** - gua bergelombang, pilar, koin.
10. **Pertarungan Tank** - gelombang musuh (biasa, berat, cepat), tembok pelindung.

## Instalasi & menjalankan
```bash
pip install -r requirements.txt
python launcher.py              # layar penuh
python launcher.py --windowed   # mode jendela (monitor biasa / debugging)
./jalankan.sh                   # sama dengan di atas
```
Raspberry Pi OS: `sudo apt install python3-pygame` atau `pip install pygame-ce --break-system-packages`.

## Kontrol
| Fungsi | Joystick | Keyboard |
|---|---|---|
| Gerak / pilih menu | Stick kiri / D-pad | Panah / WASD |
| Aksi (lompat, tembak, pilih) | A (0) | Spasi / Z |
| Rem (Balapan) | B (1) | X |
| Jeda | Start (7) | P / Enter |
| Kembali ke menu | Select (6) | ESC / Backspace |
| Layar penuh <-> jendela | - | F11 |

Nomor tombol berbeda di joystick Anda? Jalankan `python cek_joystick.py`, lalu mis.
`ELEKTRIS_BACK_BTN=8 python launcher.py` untuk mengganti tombol "kembali ke menu".

## Tips Raspberry Pi
- Game memakai satu jendela bersama (tanpa berkedip antar game) dan font bawaan pygame (cepat).
- Jika FPS turun, efek (glow/partikel) otomatis dikurangi.
- Layar kosong/hitam di fullscreen? Coba `--windowed`, atau `SDL_VIDEODRIVER=kmsdrm python launcher.py` (tanpa desktop).
- Skor tertinggi disimpan di `~/.elektris_games.json`.

---
Copyright (c) Creative by cellskyprjct
