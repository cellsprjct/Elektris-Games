"""Skor tertinggi disimpan di ~/.elektris_games.json (aman jika tidak bisa ditulis)."""
import json
import os

_PATH = os.path.join(os.path.expanduser("~"), ".elektris_games.json")
_data = None


def _load():
    global _data
    if _data is None:
        try:
            with open(_PATH, "r", encoding="utf-8") as f:
                _data = json.load(f)
            if not isinstance(_data, dict):
                _data = {}
        except (OSError, ValueError):
            _data = {}
    return _data


def get(key):
    try:
        return int(_load().get(key, 0))
    except (TypeError, ValueError):
        return 0


def submit(key, score):
    """Simpan jika skor baru lebih tinggi. Mengembalikan True bila rekor baru."""
    score = int(score)
    if score <= get(key):
        return False
    _load()[key] = score
    try:
        tmp = _PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_data, f)
        os.replace(tmp, _PATH)
    except OSError:
        pass  # tetap jalan walau disk read-only
    return True
