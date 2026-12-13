import os


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def format_rupiah(angka):
    """Mengubah 35000.0 -> 'Rp 35.000' secara konsisten."""
    if angka is None:
        return "-"
    return "Rp " + f"{int(round(angka)):,}".replace(",", ".")