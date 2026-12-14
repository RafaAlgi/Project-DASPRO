import os
from datetime import datetime


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def format_rupiah(angka):
    if angka is None:
        return "-"
    return "Rp " + f"{int(round(angka)):,}".replace(",", ".")


def format_tanggal(teks):
    """Ubah '2026-12-14' (atau '2026-12-14 09:30:00') menjadi '14-12-2026' (NF-07)."""
    if not teks:
        return "-"
    try:
        return datetime.strptime(str(teks)[:10], "%Y-%m-%d").strftime("%d-%m-%Y")
    except ValueError:
        return str(teks)


def baca_tanggal(teks):
    """Ubah ketikan pengguna '14-12-2026' menjadi '2026-12-14' (format di database).
    Kalau formatnya salah, hasilnya None."""
    try:
        return datetime.strptime(teks.strip(), "%d-%m-%Y").strftime("%Y-%m-%d")
    except ValueError:
        return None
