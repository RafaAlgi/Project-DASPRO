# =====================================================================
# auth.py - Akun & hak akses Restokin (versi CLI)
#
# Isi file ini:
#   - hash password (NF-09)
#   - login, kunci akun 15 menit setelah 5 kali salah (NF-12)
#   - pembatasan akses berdasarkan peran (NF-10)
#   - tambah pengguna & ubah peran (F-47, F-48)
#
# Ada dua peran: "pemilik" (akses penuh) dan "staf" (akses terbatas).
# Hanya memakai pustaka bawaan Python.
# =====================================================================
import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timedelta
from getpass import getpass

from database import get_connection
from utils import clear

ROLES = ["pemilik", "staf"]
MAKS_GAGAL = 5                          # salah password sebanyak ini -> akun dikunci
LAMA_KUNCI = timedelta(minutes=15)      # lama akun dikunci
MENIT_SESI = 30                         # sesi berakhir kalau tidak ada aktivitas sekian menit
ITERASI = 100000                        # jumlah putaran hash (makin besar makin sulit ditebak)
FORMAT_WAKTU = "%Y-%m-%d %H:%M:%S"


# ---------- Password ----------
def hash_password(pw):
    """Mengacak password. Hasilnya berbentuk 'pbkdf2$iterasi$garam$hasil'."""
    garam = secrets.token_hex(16)       # garam = teks acak supaya hasil hash selalu beda
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(garam), ITERASI).hex()
    return f"pbkdf2${ITERASI}${garam}${h}"


def cek_password(pw, tersimpan):
    """True kalau password yang diketik cocok dengan hash di database."""
    try:
        _, iterasi, garam, h = tersimpan.split("$")
        hasil = hashlib.pbkdf2_hmac("sha256", pw.encode(),
                                    bytes.fromhex(garam), int(iterasi)).hex()
    except (ValueError, AttributeError):
        return False                    # bukan format hash -> dianggap salah
    return hmac.compare_digest(hasil, h)


# ---------- Bantuan database ----------
def _query(sql, params=(), one=False):
    conn = get_connection()
    conn.row_factory = sqlite3.Row      # hasil bisa dipanggil lewat nama kolom
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    if one:
        return rows[0] if rows else None
    return rows


def _execute(sql, params=()):
    conn = get_connection()
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def ada_pengguna():
    return _query("SELECT COUNT(*) AS n FROM pengguna", one=True)["n"] > 0


def validasi(username, pw, pw2=None):
    """Mengembalikan pesan error, atau None kalau semuanya benar."""
    if not username or not pw:
        return "Username dan password wajib diisi."
    if not (3 <= len(username) <= 30) or " " in username:
        return "Username 3-30 karakter dan tanpa spasi."
    if len(pw) < 8:
        return "Password minimal 8 karakter."
    if pw2 is not None and pw != pw2:
        return "Konfirmasi password tidak cocok."
    if _query("SELECT id_pengguna FROM pengguna WHERE username = ? COLLATE NOCASE",
              (username,), one=True):
        return "Username sudah dipakai."
    return None


def _tunggu():
    input("\nTekan Enter untuk lanjut...")


# ---------- Pembuatan akun pemilik pertama ----------
def buat_pemilik_pertama():
    print("\n==== Buat Akun Pemilik Pertama ====")
    print("Belum ada akun. Akun ini akan menjadi pemilik toko.\n")
    while True:
        username = input("Username : ").strip()
        pw = getpass("Password (min. 8 karakter) : ")
        pw2 = getpass("Ulangi password : ")
        error = validasi(username, pw, pw2)
        if error:
            print(f"! {error}\n")
            continue
        _execute("INSERT INTO pengguna (username, kata_sandi, peran) VALUES (?, ?, 'pemilik')",
                 (username, hash_password(pw)))
        print("\nAkun pemilik berhasil dibuat. Silakan login.")
        return


# ---------- Login ----------
def coba_login(username, pw):
    """Mengembalikan (sesi, pesan). sesi bernilai None kalau login gagal."""
    user = _query("SELECT * FROM pengguna WHERE username = ? COLLATE NOCASE",
                  (username,), one=True)
    if user is None:
        return None, "Username atau password salah."

    sekarang = datetime.now()
    gagal = user["jumlah_gagal"] or 0

    # 1) Cek apakah akun sedang dikunci
    if user["waktu_kunci"]:
        kunci_sampai = datetime.strptime(user["waktu_kunci"], FORMAT_WAKTU)
        if sekarang < kunci_sampai:
            sisa = int((kunci_sampai - sekarang).total_seconds() // 60) + 1
            return None, f"Akun terkunci. Coba lagi dalam {sisa} menit."
        gagal = 0   # masa kunci sudah lewat, hitungan mulai dari nol

    # 2) Password benar -> reset hitungan, sesi dimulai
    if cek_password(pw, user["kata_sandi"]):
        _execute("UPDATE pengguna SET jumlah_gagal = 0, waktu_kunci = NULL "
                 "WHERE id_pengguna = ?", (user["id_pengguna"],))
        sesi = {"id_pengguna": user["id_pengguna"],
                "username": user["username"],
                "peran": user["peran"]}
        return sesi, f"Login berhasil. Selamat datang, {user['username']}!"

    # 3) Password salah -> tambah hitungan, kunci kalau sudah mencapai batas
    gagal += 1
    if gagal >= MAKS_GAGAL:
        kunci = (sekarang + LAMA_KUNCI).strftime(FORMAT_WAKTU)
        _execute("UPDATE pengguna SET jumlah_gagal = ?, waktu_kunci = ? "
                 "WHERE id_pengguna = ?", (gagal, kunci, user["id_pengguna"]))
        menit = int(LAMA_KUNCI.total_seconds() // 60)
        return None, f"Password salah {MAKS_GAGAL} kali. Akun dikunci {menit} menit."
    _execute("UPDATE pengguna SET jumlah_gagal = ?, waktu_kunci = NULL "
             "WHERE id_pengguna = ?", (gagal, user["id_pengguna"]))
    return None, "Username atau password salah."


def layar_login():
    """Menampilkan form login. Mengembalikan data sesi, atau None kalau keluar."""
    while True:
        print("\n==== Login Restokin ====")
        username = input("Username (kosongkan untuk keluar) : ").strip()
        if not username:
            return None
        pw = getpass("Password : ")
        sesi, pesan = coba_login(username, pw)
        print(pesan)
        if sesi:
            return sesi


# ---------- Sesi & hak akses ----------
def segarkan_sesi(sesi):
    """Ambil ulang data dari database, supaya perubahan peran langsung berlaku.
    Mengembalikan None kalau akunnya sudah tidak ada (otomatis logout)."""
    user = _query("SELECT id_pengguna, username, peran FROM pengguna WHERE id_pengguna = ?",
                  (sesi["id_pengguna"],), one=True)
    return dict(user) if user else None


def akses_ditolak(peran, nama_fitur):
    """Dipakai di menu yang khusus pemilik (NF-10).
    Mengembalikan True (dan mencetak pesan) kalau penggunanya bukan pemilik."""
    if peran == "pemilik":
        return False
    print(f"\nAkses ditolak: '{nama_fitur}' hanya untuk pemilik toko.")
    return True


def konfirmasi_password(sesi, percobaan=3):
    """Minta pemilik mengetik ulang password sebelum aksi berbahaya.
    Mengembalikan True kalau cocok. Dibatalkan setelah 'percobaan' kali salah."""
    user = _query("SELECT kata_sandi FROM pengguna WHERE id_pengguna = ?",
                  (sesi["id_pengguna"],), one=True)
    if user is None:
        return False
    for _ in range(percobaan):
        if cek_password(getpass("Ketik ulang password kamu untuk melanjutkan : "),
                        user["kata_sandi"]):
            return True
        print("Password salah.")
    return False


# ---------- Tambah pengguna & ubah peran ----------
def tambah_pengguna(sesi, username, pw, peran):
    if sesi["peran"] != "pemilik":
        return "Akses ditolak."
    if peran not in ROLES:
        return "Peran tidak dikenal."
    error = validasi(username, pw)
    if error:
        return error
    _execute("INSERT INTO pengguna (username, kata_sandi, peran) VALUES (?, ?, ?)",
             (username, hash_password(pw), peran))
    return f"Pengguna {username} berhasil ditambahkan sebagai {peran}."


def ubah_peran(sesi, id_target, peran):
    if sesi["peran"] != "pemilik":
        return "Hanya pemilik yang boleh mengubah peran."
    if peran not in ROLES:
        return "Peran tidak dikenal."
    target = _query("SELECT id_pengguna, username FROM pengguna WHERE id_pengguna = ?",
                    (id_target,), one=True)
    if target is None:
        return "Pengguna tidak ditemukan."
    if target["id_pengguna"] == sesi["id_pengguna"]:
        return "Kamu tidak bisa mengubah peranmu sendiri."   # supaya pemilik terakhir aman
    _execute("UPDATE pengguna SET peran = ? WHERE id_pengguna = ?", (peran, id_target))
    return f"Peran {target['username']} diubah menjadi {peran}."


def tampilkan_daftar_pengguna():
    sekarang = datetime.now()
    rows = _query("SELECT id_pengguna, username, peran, waktu_kunci FROM pengguna "
                  "ORDER BY id_pengguna")
    print(f"{'ID':<5}{'Username':<20}{'Peran':<10}Status")
    print("-" * 50)
    for r in rows:
        status = "Normal"
        if r["waktu_kunci"] and datetime.strptime(r["waktu_kunci"], FORMAT_WAKTU) > sekarang:
            status = f"Terkunci s/d {r['waktu_kunci']}"
        print(f"{r['id_pengguna']:<5}{r['username']:<20}{r['peran']:<10}{status}")


def _pilih_peran():
    for i, r in enumerate(ROLES, start=1):
        print(f"{i}. {r}")
    p = input("Pilih peran : ").strip()
    if p.isdigit() and 1 <= int(p) <= len(ROLES):
        return ROLES[int(p) - 1]
    return None


def menu_pengguna(sesi):
    """Menu Kelola Pengguna (F-47 tambah pengguna, F-48 ubah peran). Khusus pemilik."""
    if akses_ditolak(sesi["peran"], "Kelola Pengguna"):
        return
    while True:
        clear()
        print("\n==== Kelola Pengguna ====\n")
        tampilkan_daftar_pengguna()
        print("\n1. Tambah pengguna (F-47)")
        print("2. Ubah peran (F-48)")
        print("0. Kembali")
        p = input("Masukkan pilihanmu : ").strip()

        if p == "0":
            return
        elif p == "1":
            print("\n-- Tambah Pengguna --")
            username = input("Username : ").strip()
            pw = getpass("Password awal (min. 8 karakter) : ")
            peran = _pilih_peran()
            print(tambah_pengguna(sesi, username, pw, peran) if peran else "Pilihan peran tidak valid.")
            _tunggu()
        elif p == "2":
            print("\n-- Ubah Peran --")
            id_target = input("ID pengguna : ").strip()
            if not id_target.isdigit():
                print("ID harus berupa angka.")
            else:
                peran = _pilih_peran()
                print(ubah_peran(sesi, int(id_target), peran) if peran else "Pilihan peran tidak valid.")
            _tunggu()
        else:
            print("Pilihan tidak valid!")
            _tunggu()
