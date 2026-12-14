from datetime import datetime
from database import get_connection, init_db
from crud_produk import lihat_produk, cek_status_stok
from utils import clear

try:
    from riwayat import riwayat_stok
except ImportError:
    riwayat_stok = None


def mutasi_stok(id_pengguna, jenis_mutasi):
    """Menangani Tambah Stok, Kurang Stok, dan Koreksi/Opname."""
    judul = {
        "tambah": "TAMBAH STOK MASUK",
        "kurang": "PENGURANGAN STOK / RUSAK / HILANG",
        "koreksi": "KOREKSI STOK / STOK OPNAME",
    }
    print(f"\n=== {judul[jenis_mutasi]} ===")
    lihat_produk()

    sku = input("\nMasukkan kode SKU produk : ").strip().upper()
    if sku == "":
        print("Error: SKU tidak boleh kosong!")
        return

    conn = get_connection()
    with conn:
        produk = conn.execute("""
            SELECT id_produk, nama_produk, stok, batas_stok_min
            FROM produk
            WHERE sku = ? AND status_arsip = 0
        """, (sku,)).fetchone()
    conn.close()

    if not produk:
        print(f"Produk aktif dengan SKU '{sku}' tidak ditemukan.")
        return

    id_produk, nama_produk, stok_lama, batas_min = produk
    print(f"Produk       : {nama_produk} ({sku})")
    print(f"Stok Sistem  : {stok_lama} unit (Batas min: {batas_min})")

    try:
        if jenis_mutasi == "tambah":
            jumlah = int(input("Jumlah stok masuk   : ").strip())
            if jumlah <= 0:
                print("Error: Jumlah stok masuk minimal 1 unit!")
                return
            stok_baru = stok_lama + jumlah
            selisih = jumlah

        elif jenis_mutasi == "kurang":
            jumlah = int(input("Jumlah stok keluar  : ").strip())
            if jumlah <= 0:
                print("Error: Jumlah stok keluar minimal 1 unit!")
                return
            if jumlah > stok_lama:
                print(f"Error: Stok tidak mencukupi! Stok saat ini hanya {stok_lama} unit.")
                return
            stok_baru = stok_lama - jumlah
            selisih = -jumlah

        else:  # koreksi (stok opname)
            stok_fisik = int(input("Jumlah stok fisik aktual : ").strip())
            if stok_fisik < 0:
                print("Error: Stok fisik tidak boleh negatif!")
                return
            if stok_fisik == stok_lama:
                print("Info: Stok fisik sama dengan stok sistem, tidak ada perubahan.")
                return
            stok_baru = stok_fisik
            selisih = stok_fisik - stok_lama
            jumlah = abs(selisih)

    except ValueError:
        print("Error: Input jumlah harus berupa angka bulat!")
        return

    alasan = input("Alasan / Keterangan (wajib diisi) : ").strip()
    if alasan == "":
        print("Error: Alasan mutasi stok wajib diisi untuk jejak audit!")
        return

    status_baru = cek_status_stok(stok_baru, batas_min or 0)
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print("\n--- Ringkasan Mutasi Stok ---")
    print(f"Produk       : {nama_produk} ({sku})")
    print(f"Jenis Mutasi : {jenis_mutasi.upper()}")
    print(f"Perubahan    : {stok_lama} -> {stok_baru} unit (Selisih: {selisih:+d})")
    print(f"Status Baru  : {status_baru}")
    print(f"Alasan       : {alasan}")

    if input("\nSimpan mutasi stok ini? (y/n): ").strip().lower() != "y":
        print("Mutasi stok dibatalkan.")
        return

    conn = get_connection()
    with conn:
        # 1. Perbarui stok dan status_stok di tabel produk
        conn.execute("""
            UPDATE produk
            SET stok = ?, status_stok = ?
            WHERE id_produk = ?
        """, (stok_baru, status_baru, id_produk))

        # 2. Catat jejak audit ke tabel mutasi_stok (dibaca langsung oleh riwayat.py)
        conn.execute("""
            INSERT INTO mutasi_stok (id_pengguna, id_produk, jenis_mutasi, jumlah, selisih, tanggal, alasan)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (id_pengguna, id_produk, jenis_mutasi, jumlah, selisih, waktu, alasan))
    conn.close()

    print(f"Berhasil! Stok '{nama_produk}' diperbarui menjadi {stok_baru} unit dan tercatat di mutasi stok.")


def menu_stok(id_pengguna=1):
    init_db()
    while True:
        print("\n=== MENU MANAJEMEN STOK ===")
        print("1. Tambah Stok Masuk ")
        print("2. Kurangi Stok / Rusak / Hilang ")
        print("3. Koreksi Stok / Stok Opname ")
        print("4. Lihat Riwayat Mutasi Stok")
        print("0. Kembali")
        pilihan = input("Masukkan pilihan menu dengan angka : ").strip()

        if pilihan == "1":
            mutasi_stok(id_pengguna, "tambah")
        elif pilihan == "2":
            mutasi_stok(id_pengguna, "kurang")
        elif pilihan == "3":
            mutasi_stok(id_pengguna, "koreksi")
        elif pilihan == "4":
            if riwayat_stok is not None:
                riwayat_stok()
            else:
                print("\nInfo: File riwayat.py belum digabung ke branch ini.")
        elif pilihan == "0":
            print("Kembali ke menu utama.")
            break
        else:
            print("Masukan tidak valid.")