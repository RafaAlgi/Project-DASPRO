import os


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def format_rupiah(angka):
    if angka is None:
        return "-"
    return "Rp " + f"{int(round(angka)):,}".replace(",", ".")