# =====================================================================
# app.py — Akun & hak akses Restokin (SEMUA PYTHON, memakai Streamlit)
#
# Fitur: pembuatan akun pemilik pertama, login, logout, sesi 30 menit,
#        tambah pengguna, ubah peran. Ada dua peran: "pemilik" dan "staf".
#
# Cara menjalankan:
#   1. Di terminal ketik:   pip install streamlit
#   2. Lalu ketik:          streamlit run app.py
#   3. Browser terbuka otomatis (alamatnya http://localhost:8501)
#
# CARA KERJA STREAMLIT (penting dipahami):
#   Setiap kali ada tombol ditekan, Streamlit menjalankan ULANG seluruh file ini dari atas.
#   Karena itu data yang harus "diingat" (siapa yang login, sedang di halaman mana)
#   disimpan di st.session_state. Anggap saja st.session_state sebagai "buku catatan"
#   yang tidak ikut terhapus saat file dijalankan ulang.
#
# Urutan isi file ini (dari atas ke bawah):
#   A. Mengambil alat bantu (import)
#   B. Pengaturan
#   C. Fungsi bantu (database, kata sandi, dll.)
#   D. Fungsi untuk tiap halaman
#   E. Bagian utama (menentukan halaman mana yang tampil)
# =====================================================================


# ---------------------------------------------------------------------
# A. MENGAMBIL ALAT BANTU
# "import" artinya meminjam kode yang sudah dibuat orang lain.
# ---------------------------------------------------------------------
import time              # untuk membaca jam sekarang
import sqlite3           # untuk membaca/menulis database SQLite
import hashlib           # untuk mengacak kata sandi
import secrets           # untuk membuat teks acak (dipakai sebagai "garam" kata sandi)
import streamlit as st   # Streamlit; kita singkat namanya jadi "st"

# Dari file database.py milikmu: get_connection = membuka database, init_db = membuat tabel
from database import get_connection, init_db


# ---------------------------------------------------------------------
# B. PENGATURAN
# ---------------------------------------------------------------------
# Baris ini HARUS menjadi perintah Streamlit yang pertama.
# layout="wide" membuat halaman memakai seluruh lebar layar.
st.set_page_config(page_title="Restokin", layout="wide")

BATAS_GAGAL = 5      # salah kata sandi sebanyak ini -> akun dikunci
MENIT_KUNCI = 15     # akun dikunci selama sekian menit
MENIT_SESI = 30      # login berakhir kalau sekian menit tidak ada aktivitas

# Daftar pilihan peran yang tampil di layar (urutannya dipakai di bawah)
PILIHAN_PERAN = ["Pemilik toko", "Staf operasional"]

# Catatan awal di "buku catatan" (session_state). Dibuat sekali saja di awal.
# Kiri = nama catatan, kanan = isi awalnya.
catatan_awal = {
    "id_pengguna": None,       # None = belum ada yang login
    "terakhir_aktif": 0,       # kapan terakhir kali pengguna menekan sesuatu
    "halaman": "dashboard",    # halaman yang sedang dibuka setelah login
    "id_target": None,         # id pengguna yang sedang diubah perannya
    "status_login": "form",    # tampilan halaman login: "form", "gagal", atau "terkunci"
    "ke": None,                # percobaan gagal yang ke berapa
    "sisa": None,              # sisa percobaan sebelum dikunci
    "waktu_buka": 0,           # kapan akun yang terkunci boleh dipakai lagi
    "pesan": None,             # pesan singkat untuk ditampilkan sekali
    "db_siap": False,          # sudah membuat tabel database atau belum
}
for nama, isi in catatan_awal.items():       # ulangi untuk setiap catatan
    if nama not in st.session_state:         # hanya dibuat kalau belum ada
        st.session_state[nama] = isi

# Membuat tabel database kalau belum ada (hanya sekali per sesi)
if st.session_state["db_siap"] == False:
    init_db()
    st.session_state["db_siap"] = True


# ---------------------------------------------------------------------
# C. FUNGSI BANTU
# "def" membuat fungsi = potongan kode yang diberi nama, supaya bisa dipanggil berkali-kali.
# ---------------------------------------------------------------------

def buka_db():
    """Membuka database dan mengembalikannya."""
    conn = get_connection()           # get_connection() ada di database.py milikmu
    conn.row_factory = sqlite3.Row    # supaya data bisa dipanggil lewat nama kolom: baris["username"]
    return conn


def ada_pengguna():
    """True kalau sudah ada pengguna di database, False kalau masih kosong."""
    conn = buka_db()
    hasil = conn.execute("SELECT COUNT(*) FROM pengguna").fetchone()   # hitung jumlah baris tabel pengguna
    conn.close()
    return hasil[0] > 0


def cari_pengguna_nama(username):
    """Mencari pengguna berdasarkan nama pengguna. Hasilnya None kalau tidak ketemu."""
    conn = buka_db()
    # Tanda tanya (?) diisi oleh isi tanda kurung di belakangnya. Cara ini aman dari serangan SQL injection.
    # Tanda koma di (username,) wajib ada kalau isinya cuma satu.
    pengguna = conn.execute("SELECT * FROM pengguna WHERE username = ?", (username,)).fetchone()
    conn.close()
    return pengguna


def cari_pengguna_id(id_pengguna):
    """Mencari pengguna berdasarkan id. Hasilnya None kalau tidak ketemu."""
    conn = buka_db()
    pengguna = conn.execute("SELECT * FROM pengguna WHERE id_pengguna = ?", (id_pengguna,)).fetchone()
    conn.close()
    return pengguna


def acak_password(password):
    """Mengacak kata sandi sebelum disimpan, jadi di database tidak tersimpan apa adanya.
    "Garam" = teks acak yang ditambahkan, supaya dua orang dengan kata sandi sama tetap beda hasilnya."""
    garam = secrets.token_hex(16)
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode(), garam.encode(), 100000)
    return garam + ":" + hasil.hex()           # disimpan dalam bentuk "garam:hasil"


def cek_password(password, tersimpan):
    """Mengecek apakah kata sandi yang diketik cocok dengan yang tersimpan. Hasilnya True/False."""
    try:
        garam, hasil_lama = tersimpan.split(":")      # pisahkan "garam:hasil" menjadi dua bagian
    except ValueError:                                # kalau formatnya tidak sesuai, anggap salah
        return False
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode(), garam.encode(), 100000)
    return secrets.compare_digest(hasil.hex(), hasil_lama)


def nama_peran(peran):
    """Mengubah 'pemilik' menjadi 'Pemilik toko' dan 'staf' menjadi 'Staf operasional' (untuk tampilan)."""
    if peran == "pemilik":
        return "Pemilik toko"
    return "Staf operasional"


def tampilkan_pesan():
    """Menampilkan pesan singkat (kalau ada) lalu menghapusnya supaya tidak muncul dua kali."""
    if st.session_state["pesan"] is not None:
        st.info(st.session_state["pesan"])
        st.session_state["pesan"] = None


def keluar():
    """Logout: hapus catatan login lalu ulangi halaman dari awal."""
    st.session_state["id_pengguna"] = None
    st.session_state["halaman"] = "dashboard"
    st.session_state["status_login"] = "form"
    st.rerun()      # st.rerun() = jalankan ulang file dari atas. Baris setelahnya tidak dijalankan.


# ---------------------------------------------------------------------
# D. HALAMAN-HALAMAN
# ---------------------------------------------------------------------

# ===== D1. MEMBUAT AKUN PEMILIK PERTAMA (muncul sekali, saat database masih kosong) =====
def halaman_setup():
    # ISI SENDIRI: halaman ini belum ada di Figma-mu, jadi tampilannya dibuat sederhana.
    kiri, tengah, kanan = st.columns([1, 2, 1])     # tiga kolom; isi ditaruh di kolom tengah
    with tengah:
        st.caption("LANGKAH PERTAMA")
        st.title("Buat akun pemilik")
        st.write("Akun ini memegang akses penuh dan bisa menambah staf.")

        # st.form = kumpulan isian yang baru diproses saat tombol kirim ditekan
        with st.form("form_setup"):
            username = st.text_input("Nama pengguna")
            password = st.text_input("Kata sandi (minimal 8 karakter)", type="password")
            ulangi = st.text_input("Ulangi kata sandi", type="password")
            kirim = st.form_submit_button("Buat akun pemilik", type="primary")

        if kirim:                                    # tombol ditekan
            username = username.strip()              # strip() membuang spasi di pinggir
            if username == "":
                st.error("Nama pengguna wajib diisi.")
            elif len(password) < 8:                  # len() = menghitung jumlah huruf
                st.error("Kata sandi minimal 8 karakter.")
            elif password != ulangi:
                st.error("Kata sandi dan pengulangannya tidak sama.")
            else:
                # Semua isian benar -> simpan ke database
                conn = buka_db()
                conn.execute("INSERT INTO pengguna (username, kata_sandi, peran) VALUES (?, ?, 'pemilik')",
                             (username, acak_password(password)))
                conn.commit()                        # commit = simpan perubahan secara permanen
                conn.close()
                st.session_state["pesan"] = "Akun pemilik berhasil dibuat. Silakan masuk."
                st.rerun()


# ===== D2. LOGIN =====
# Halaman login punya 3 tampilan, dibedakan oleh catatan "status_login":
#   "form"     = form biasa
#   "gagal"    = nama pengguna / kata sandi salah
#   "terkunci" = akun dikunci sementara

def proses_login(username, password):
    """Dipanggil saat tombol Masuk ditekan. Fungsi ini TIDAK menampilkan apa-apa,
    hanya memutuskan tampilan berikutnya lalu menjalankan ulang halaman."""
    user = cari_pengguna_nama(username)

    # LANGKAH 1: nama pengguna tidak ada di database
    # ("ke" dikosongkan supaya orang tidak bisa menebak nama pengguna mana yang terdaftar)
    if user is None:
        st.session_state["status_login"] = "gagal"
        st.session_state["ke"] = None
        st.session_state["sisa"] = None
        st.rerun()

    # LANGKAH 2: apakah akun sedang dikunci? Waktu buka kunci disimpan di kolom waktu_kunci.
    if user["waktu_kunci"] is not None:
        waktu_buka = float(user["waktu_kunci"])         # ubah tulisan jadi angka
        if time.time() < waktu_buka:                    # jam sekarang masih sebelum waktu buka
            st.session_state["status_login"] = "terkunci"
            st.session_state["waktu_buka"] = waktu_buka
            st.rerun()

    # LANGKAH 3: kata sandi benar -> login berhasil
    if cek_password(password, user["kata_sandi"]):
        conn = buka_db()
        conn.execute("UPDATE pengguna SET jumlah_gagal = 0, waktu_kunci = NULL WHERE id_pengguna = ?",
                     (user["id_pengguna"],))
        conn.commit()
        conn.close()
        st.session_state["id_pengguna"] = user["id_pengguna"]    # catat siapa yang login
        st.session_state["terakhir_aktif"] = time.time()
        st.session_state["halaman"] = "dashboard"
        st.session_state["status_login"] = "form"
        st.rerun()

    # LANGKAH 4: kata sandi salah -> tambah hitungan gagal
    gagal = user["jumlah_gagal"] + 1
    conn = buka_db()

    if gagal >= BATAS_GAGAL:
        # Sudah 5 kali salah -> kunci akun. Waktu buka = jam sekarang + 15 menit (dihitung dalam detik).
        waktu_buka = time.time() + MENIT_KUNCI * 60
        conn.execute("UPDATE pengguna SET jumlah_gagal = 0, waktu_kunci = ? WHERE id_pengguna = ?",
                     (str(waktu_buka), user["id_pengguna"]))     # str() = ubah angka jadi tulisan
        st.session_state["status_login"] = "terkunci"
        st.session_state["waktu_buka"] = waktu_buka
    else:
        conn.execute("UPDATE pengguna SET jumlah_gagal = ? WHERE id_pengguna = ?",
                     (gagal, user["id_pengguna"]))
        st.session_state["status_login"] = "gagal"
        st.session_state["ke"] = gagal
        st.session_state["sisa"] = BATAS_GAGAL - gagal

    conn.commit()
    conn.close()
    st.rerun()


def tampilkan_form_login():
    """Tampilan 1: form login biasa."""
    st.caption("SELAMAT DATANG")
    st.title("Masuk ke Restokin")
    st.write("Gunakan akun dari pemilik toko untuk melanjutkan.")
    tampilkan_pesan()

    with st.form("form_login"):
        username = st.text_input("Nama pengguna", placeholder="dina.pemilik")
        password = st.text_input("Kata sandi", type="password")
        kirim = st.form_submit_button("Masuk", type="primary")

    if kirim:
        proses_login(username.strip(), password)

    st.info("Akun dikunci setelah 5 kali salah. Tunggu 15 menit sebelum mencoba lagi. "
            "Sesi berakhir setelah 30 menit tanpa aktivitas.")
    st.caption("Akses mengikuti peran: Pemilik toko atau Staf operasional.")


def tampilkan_gagal():
    """Tampilan 2: nama pengguna atau kata sandi salah."""
    st.caption("LOGIN · GAGAL MASUK")
    st.title("Nama pengguna atau kata sandi salah")

    tulisan = "Periksa ejaan nama pengguna dan kata sandi, lalu coba lagi."
    if st.session_state["ke"] is not None:
        tulisan = tulisan + " Ini percobaan gagal ke-" + str(st.session_state["ke"]) \
                  + " dari " + str(BATAS_GAGAL) + "."
        st.write(tulisan)
        st.error("Sisa " + str(st.session_state["sisa"]) + " percobaan sebelum akun dikunci.")
    else:
        st.write(tulisan)

    if st.button("Coba lagi"):
        st.session_state["status_login"] = "form"
        st.rerun()


def tampilkan_terkunci():
    """Tampilan 3: akun dikunci sementara, lengkap dengan hitung mundur."""
    waktu_buka = st.session_state["waktu_buka"]
    tanggal = time.strftime("%d-%m-%Y pukul %H.%M", time.localtime(waktu_buka))   # contoh: 13-11-2026 pukul 10.45

    st.caption("LOGIN · AKUN TERKUNCI")
    st.title("Akun dikunci sementara")
    st.write("Anda salah masuk " + str(BATAS_GAGAL) + " kali. Tunggu " + str(MENIT_KUNCI)
             + " menit dan coba lagi setelah " + tanggal + ".")
    st.error("Akun akan terbuka kembali setelah " + str(MENIT_KUNCI) + " menit.")

    # st.empty() = tempat kosong yang isinya bisa diganti-ganti, cocok untuk hitung mundur
    tempat_tombol = st.empty()

    sisa = int(waktu_buka - time.time())          # sisa detik yang harus ditunggu
    while sisa > 0:                               # ulangi selama waktunya belum habis
        menit = sisa // 60                        # // = pembagian dibulatkan ke bawah
        detik = sisa % 60                         # % = sisa hasil bagi
        tulisan = "Masuk (tunggu " + str(menit) + ":" + str(detik).zfill(2) + ")"   # zfill(2): 5 jadi 05
        # Tombol abu-abu yang tidak bisa ditekan (disabled). key harus beda tiap putaran.
        tempat_tombol.button(tulisan, disabled=True, key="tunggu_" + str(sisa))
        time.sleep(1)                             # tunggu 1 detik
        sisa = int(waktu_buka - time.time())

    # Waktu habis -> kembali ke form login
    st.session_state["status_login"] = "form"
    st.rerun()


def halaman_login():
    """Halaman login: kolom kiri = branding, kolom kanan = salah satu dari 3 tampilan."""
    kiri, kanan = st.columns(2, gap="large")

    with kiri:
        # ISI SENDIRI: tulisan-tulisan ini sesuaikan dengan Figma
        st.title("Restokin")
        st.caption("TOKO KECIL, LANGKAH LEBIH PASTI.")
        st.header("Stok lebih terarah. Keputusan tetap di tangan Anda.")
        st.write("Catat penjualan, antisipasi restock, dan tinjau saran harga tanpa harus paham statistik.")

    with kanan:
        status = st.session_state["status_login"]
        if status == "gagal":
            tampilkan_gagal()
        elif status == "terkunci":
            tampilkan_terkunci()
        else:
            tampilkan_form_login()


# ===== D3. MENU DI SISI KIRI (setelah login) =====
def tampilkan_menu(pengguna):
    with st.sidebar:
        st.subheader("Restokin")

        if st.button("Dashboard"):
            st.session_state["halaman"] = "dashboard"
            st.rerun()

        # Menu ini hanya muncul untuk pemilik. Staf tidak melihatnya.
        if pengguna["peran"] == "pemilik":
            if st.button("Kelola pengguna"):
                st.session_state["halaman"] = "pengguna"
                st.rerun()

        st.divider()                                   # garis pemisah
        st.write(pengguna["username"])
        st.caption(nama_peran(pengguna["peran"]))
        if st.button("Keluar"):
            keluar()


# ===== D4. DASHBOARD (boleh dibuka pemilik DAN staf) =====
def halaman_dashboard(pengguna):
    st.title("Halo, " + pengguna["username"])
    st.write("Anda masuk sebagai " + nama_peran(pengguna["peran"]) + ".")
    tampilkan_pesan()

    # ISI SENDIRI: ganti dengan isi dashboard dari Figma.
    # Contoh menampilkan isi yang berbeda untuk pemilik dan staf:
    with st.container(border=True):
        st.subheader("Ringkasan")
        if pengguna["peran"] == "pemilik":
            st.write("Bagian khusus pemilik (harga, ekspor, kelola pengguna) ditaruh di sini.")
        else:
            st.write("Bagian untuk staf operasional (catat penjualan, mutasi stok) ditaruh di sini.")


# ===== D5. KELOLA PENGGUNA (HANYA pemilik) =====
def halaman_pengguna(pengguna):
    st.title("Kelola pengguna")
    tampilkan_pesan()

    # ----- Daftar pengguna -----
    with st.container(border=True):
        st.subheader("Daftar pengguna")

        conn = buka_db()
        semua = conn.execute("SELECT id_pengguna, username, peran FROM pengguna").fetchall()   # fetchall = ambil semua baris
        conn.close()

        for u in semua:                                # ulangi untuk setiap pengguna
            kolom_nama, kolom_peran, kolom_aksi = st.columns([3, 2, 2])
            nama = u["username"]
            if u["id_pengguna"] == pengguna["id_pengguna"]:
                nama = nama + " (Anda)"
            kolom_nama.write(nama)
            kolom_peran.write(nama_peran(u["peran"]))

            # Tombol ubah peran tidak ditampilkan untuk akun sendiri.
            # key harus beda untuk setiap tombol, jadi kita tambahkan id pengguna.
            if u["id_pengguna"] != pengguna["id_pengguna"]:
                if kolom_aksi.button("Ubah peran", key="ubah_" + str(u["id_pengguna"])):
                    st.session_state["id_target"] = u["id_pengguna"]
                    st.session_state["halaman"] = "ubah_peran"
                    st.rerun()

    # ----- Tambah pengguna -----
    with st.container(border=True):
        st.subheader("Tambah pengguna")
        with st.form("form_tambah", clear_on_submit=True):     # clear_on_submit: isian dikosongkan setelah dikirim
            username = st.text_input("Nama pengguna")
            password = st.text_input("Kata sandi (minimal 8 karakter)", type="password")
            pilihan = st.selectbox("Peran", PILIHAN_PERAN)
            kirim = st.form_submit_button("Tambah pengguna", type="primary")

        if kirim:
            username = username.strip()
            peran = "staf"                              # ubah pilihan di layar menjadi nama peran di database
            if pilihan == "Pemilik toko":
                peran = "pemilik"

            if username == "":
                st.error("Nama pengguna wajib diisi.")
            elif len(password) < 8:
                st.error("Kata sandi minimal 8 karakter.")
            elif cari_pengguna_nama(username) is not None:      # nama pengguna tidak boleh kembar
                st.error("Nama pengguna sudah dipakai.")
            else:
                conn = buka_db()
                conn.execute("INSERT INTO pengguna (username, kata_sandi, peran) VALUES (?, ?, ?)",
                             (username, acak_password(password), peran))
                conn.commit()
                conn.close()
                st.session_state["pesan"] = "Pengguna " + username + " berhasil ditambahkan."
                st.rerun()


# ===== D6. UBAH PERAN (HANYA pemilik) =====
def halaman_ubah_peran(pengguna):
    target = cari_pengguna_id(st.session_state["id_target"])

    # Kalau pengguna tidak ditemukan, atau yang dipilih akun sendiri -> kembali ke daftar.
    # (Pemilik tidak boleh mengubah peran dirinya sendiri, supaya aplikasi tidak kehilangan pemilik.)
    if target is None or target["id_pengguna"] == pengguna["id_pengguna"]:
        st.session_state["halaman"] = "pengguna"
        st.rerun()

    with st.container(border=True):
        st.subheader("Ubah peran " + target["username"])

        with st.form("form_ubah_peran"):
            # index = pilihan mana yang terpilih lebih dulu (0 = Pemilik toko, 1 = Staf operasional)
            nomor = 1
            if target["peran"] == "pemilik":
                nomor = 0
            pilihan = st.selectbox("Peran baru", PILIHAN_PERAN, index=nomor)

            # ISI SENDIRI: teks penjelasan peran. Teks Pemilik dari Figma-mu; teks Staf hanya contoh.
            st.caption("Pemilik toko: akses penuh, termasuk harga, ekspor, hapus produk, dan kelola pengguna.")
            st.caption("Staf operasional: mencatat penjualan dan mutasi stok. "
                       "Tidak bisa mengubah harga, ekspor, hapus produk, atau kelola pengguna.")

            kolom_batal, kolom_simpan = st.columns([1, 2])       # Batal 1 bagian, Simpan 2 bagian
            batal = kolom_batal.form_submit_button("Batal")
            simpan = kolom_simpan.form_submit_button("Simpan peran", type="primary")

    if batal:
        st.session_state["halaman"] = "pengguna"
        st.rerun()

    if simpan:
        peran_baru = "staf"
        if pilihan == "Pemilik toko":
            peran_baru = "pemilik"
        conn = buka_db()
        conn.execute("UPDATE pengguna SET peran = ? WHERE id_pengguna = ?", (peran_baru, target["id_pengguna"]))
        conn.commit()
        conn.close()
        st.session_state["pesan"] = "Peran " + target["username"] + " berhasil diubah."
        st.session_state["halaman"] = "pengguna"
        st.rerun()


# ---------------------------------------------------------------------
# E. BAGIAN UTAMA — menentukan halaman mana yang tampil
# ---------------------------------------------------------------------

# 1) Cek sesi: kalau sudah login tapi 30 menit tidak ada aktivitas, otomatis keluar
pengguna = None                                       # None = belum ada yang login
if st.session_state["id_pengguna"] is not None:
    lama_diam = time.time() - st.session_state["terakhir_aktif"]
    if lama_diam > MENIT_SESI * 60:
        st.session_state["id_pengguna"] = None
        st.session_state["pesan"] = "Sesi berakhir karena 30 menit tanpa aktivitas. Silakan masuk lagi."
    else:
        st.session_state["terakhir_aktif"] = time.time()      # ada aktivitas -> hitungan waktu diulang
        # Data pengguna dibaca dari database setiap kali, jadi kalau peran diubah, langsung berlaku
        pengguna = cari_pengguna_id(st.session_state["id_pengguna"])
        if pengguna is None:                                  # akun sudah tidak ada
            st.session_state["id_pengguna"] = None

# 2) Pilih halaman yang tampil
if not ada_pengguna():
    halaman_setup()                       # database kosong -> buat akun pemilik dulu
elif pengguna is None:
    halaman_login()                       # belum login
else:
    tampilkan_menu(pengguna)

    halaman = st.session_state["halaman"]
    # Staf tidak boleh membuka halaman pemilik. Kalau mencoba, dikembalikan ke dashboard.
    if (halaman == "pengguna" or halaman == "ubah_peran") and pengguna["peran"] != "pemilik":
        halaman = "dashboard"

    if halaman == "pengguna":
        halaman_pengguna(pengguna)
    elif halaman == "ubah_peran":
        halaman_ubah_peran(pengguna)
    else:
        halaman_dashboard(pengguna)