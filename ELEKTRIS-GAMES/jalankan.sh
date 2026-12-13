#!/bin/sh
# Jalankan ELEKTRIS GAMES (layar penuh). Tambah --windowed untuk mode jendela.
cd "$(dirname "$0")" || exit 1
exec python3 launcher.py "$@"
