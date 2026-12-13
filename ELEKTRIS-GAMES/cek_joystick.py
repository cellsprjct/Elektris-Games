"""Alat bantu: tampilkan nomor tombol & sumbu joystick (untuk menyesuaikan tombol Select/Start).

Jalankan:  python cek_joystick.py
Tekan tombol di joystick, lihat nomornya. Jika tombol 'kembali ke menu' berbeda dari 6,
jalankan game dengan:  ELEKTRIS_BACK_BTN=8 python launcher.py
"""
import pygame

pygame.init()
screen = pygame.display.set_mode((760, 460))
pygame.display.set_caption("Cek Joystick")
font = pygame.font.Font(None, 30)
clock = pygame.time.Clock()
pygame.joystick.init()
js = pygame.joystick.Joystick(0) if pygame.joystick.get_count() else None
running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            running = False
        elif e.type == pygame.JOYDEVICEADDED and js is None:
            js = pygame.joystick.Joystick(e.device_index)
    screen.fill((12, 16, 36))
    lines = ["ESC: keluar", ""]
    if js is None:
        lines.append("Joystick tidak terdeteksi. Colokkan lalu tunggu sebentar.")
    else:
        lines.append(f"Nama: {js.get_name()}")
        pressed = [i for i in range(js.get_numbuttons()) if js.get_button(i)]
        lines.append(f"Tombol ditekan: {pressed}")
        lines.append("Sumbu: " + "  ".join(f"{i}={js.get_axis(i):+.2f}" for i in range(js.get_numaxes())))
        lines.append("Hat (D-pad): " + str([js.get_hat(i) for i in range(js.get_numhats())]))
    for i, t in enumerate(lines):
        screen.blit(font.render(t, True, (230, 235, 255)), (24, 24 + i * 38))
    pygame.display.flip()
    clock.tick(30)
pygame.quit()
