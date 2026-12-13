import sqlite3
from contextlib import closing
from datetime import datetime
from database import get_connection, init_db
from utils import clear, format_rupiah


def lihat_produk():
    print("\n=== DAFTAR PRODUK ===")
    with closing(get_connection()) as conn:
        daftar_produk = conn.execute("""
            SELECT sku, nama_produk, stok, status_stok, harga_jual
            FROM produk
            WHERE status_arsip = 0
        """).fetchall()

    if not daftar_produk:
        print("Belum ada data produk.")
        return

    for sku, nama, stok, status, harga_jual in daftar_produk:
        print(f"SKU: {sku} | Nama: {nama} | Stok: {stok} ({status}) | Harga: {format_rupiah(harga_jual)}")


def tambah_produk(id_pengguna=1):
    clear()
    print("\n=== TAMBAH PRODUK BARU ===")

    sku = input("SKU Produk          : ").strip().upper()
    nama_produk = input("Nama Produk         : ").strip()

    if sku == "" or nama_produk == "":
        print("Error: SKU dan Nama Produk wajib diisi!")
        return

    with closing(get_connection()) as conn, conn:
        produk_lama = conn.execute(
            "SELECT id_produk, nama_produk, status_arsip FROM produk WHERE sku = ?",
            (sku,)
        ).fetchone()

        if produk_lama:
            id_lama, nama_lama, status_arsip = produk_lama
            if status_arsip == 0:
                print(f"Error: Produk aktif dengan SKU '{sku}' ({nama_lama}) sudah terdaftar!")
                return

            pulihkan = input(
                f"SKU '{sku}' pernah diarsipkan ({nama_lama}). Pulihkan produk ini? (y/n): "
            ).strip().lower()
            if pulihkan == "y":
                conn.execute("UPDATE produk SET status_arsip = 0 WHERE id_produk = ?", (id_lama,))
                print(f"Berhasil! Produk '{nama_lama}' (SKU: {sku}) telah dipulihkan ke daftar aktif.")
            else:
                print("Penambahan dibatalkan.")
            return

    try:
        stok = int(input("Stok Awal           : "))
        batas_stok_min = int(input("Batas Stok Minimum  : "))
        lead_time = int(input("Lead Time (hari)    : "))

        harga_modal = float(input("Harga Modal (Rp)    : "))
        harga_jual = float(input("Harga Jual (Rp)     : "))

        input_min = input("Harga Minimum (Rp)  : ").strip()
        input_maks = input("Harga Maksimum (Rp) : ").strip()

        if input_min == "" or input_maks == "":
            print("Error: Harga Minimum dan Harga Maksimum wajib diisi!")
            return

        harga_min = float(input_min)
        harga_maks = float(input_maks)

        if harga_min < harga_modal:
            print("Error: Harga Minimum tidak boleh lebih kecil dari Harga Modal!")
            return
        if harga_maks < harga_min:
            print("Error: Harga Maksimum tidak boleh lebih kecil dari Harga Minimum!")
            return
    except ValueError:
        print("Error: Input angka tidak valid!")
        return

    catatan = input("Catatan Produk (Enter jika kosong) : ").strip()

    if stok == 0:
        status_stok = "Habis"
    elif stok <= batas_stok_min:
        status_stok = "Menipis"
    else:
        status_stok = "Aman"

    margin = harga_jual - harga_modal

    print("\n--- Ringkasan ---")
    print("SKU         :", sku)
    print("Nama Produk :", nama_produk)
    print("Stok        :", stok, f"({status_stok})")
    print("Harga Modal :", format_rupiah(harga_modal))
    print("Harga Jual  :", format_rupiah(harga_jual))
    print("Margin      :", format_rupiah(margin))

    konfirmasi = input("\nSimpan data ini? (y/n): ").strip().lower()
    if konfirmasi != "y":
        print("Data batal disimpan.")
        return

    try:
        with closing(get_connection()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO produk (
                    sku, nama_produk, stok, batas_stok_min, status_stok,
                    harga_modal, harga_jual, harga_min, harga_maks, margin, lead_time, status_arsip
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """, (
                sku, nama_produk, stok, batas_stok_min, status_stok,
                harga_modal, harga_jual, harga_min, harga_maks, margin, lead_time
            ))

            id_produk_baru = cursor.lastrowid
            waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
                VALUES (?, ?, ?, ?, ?, 'manual')
            """, (id_pengguna, id_produk_baru, harga_jual, harga_jual, waktu))

            if catatan != "":
                cursor.execute("""
                    INSERT INTO catatan (id_produk, tanggal_catatan, isi_catatan)
                    VALUES (?, ?, ?)
                """, (id_produk_baru, waktu, catatan))

            print("Berhasil! Produk tersimpan dengan ID:", id_produk_baru)
    except sqlite3.IntegrityError:
        print(f"Error: Produk dengan SKU '{sku}' sudah terdaftar!")


def hapus_produk():
    print("\n=== HAPUS (ARSIPKAN) PRODUK ===")
    sku = input("Masukan kode SKU produk : ").strip().upper()

    with closing(get_connection()) as conn, conn:
        produk = conn.execute("""
            SELECT id_produk, nama_produk FROM produk
            WHERE sku = ? AND status_arsip = 0
        """, (sku,)).fetchone()

        if not produk:
            print(f"Produk aktif dengan SKU {sku} tidak ditemukan.")
            return

        id_produk, nama_produk = produk
        konfirmasi = input(f"Yakin akan menghapus '{nama_produk}' (SKU: {sku})? (y/n): ").strip().lower()

        if konfirmasi == "y":
            conn.execute("UPDATE produk SET status_arsip = 1 WHERE id_produk = ?", (id_produk,))
            print(f"Produk '{nama_produk}' berhasil dihapus dari daftar aktif.")
        else:
            print("Penghapusan dibatalkan.")


def edit_produk(id_pengguna=1):
    print("\n=== EDIT PRODUK ===")
    sku_cari = input("Masukkan kode SKU produk yang akan diedit : ").strip().upper()

    with closing(get_connection()) as conn:
        produk = conn.execute("""
            SELECT id_produk, sku, nama_produk, stok, batas_stok_min,
                    harga_modal, harga_jual, harga_min, harga_maks, lead_time
            FROM produk WHERE sku = ? AND status_arsip = 0
        """, (sku_cari,)).fetchone()

    if not produk:
        print(f"Produk dengan SKU '{sku_cari}' tidak ditemukan.")
        return

    (id_produk, sku_lama, nama_lama, stok_lama, batas_min_lama,
    modal_lama, jual_lama, min_lama, maks_lama, lead_lama) = produk

    print("\n--- Data Saat Ini (Tekan Enter jika tidak ingin mengubah) ---")
    try:
        sku_baru = input(f"SKU [{sku_lama}]               : ").strip().upper() or sku_lama
        nama_baru = input(f"Nama Produk [{nama_lama}]      : ").strip() or nama_lama

        in_stok = input(f"Stok [{stok_lama}]             : ").strip()
        stok_baru = int(in_stok) if in_stok != "" else stok_lama

        in_batas = input(f"Batas Stok Min [{batas_min_lama}]   : ").strip()
        batas_min_baru = int(in_batas) if in_batas != "" else batas_min_lama

        in_lead = input(f"Lead Time [{lead_lama} hari]     : ").strip()
        lead_baru = int(in_lead) if in_lead != "" else lead_lama

        in_modal = input(f"Harga Modal [{format_rupiah(modal_lama)}] : ").strip()
        modal_baru = float(in_modal) if in_modal != "" else modal_lama

        in_jual = input(f"Harga Jual [{format_rupiah(jual_lama)}]   : ").strip()
        jual_baru = float(in_jual) if in_jual != "" else jual_lama

        in_min = input(f"Harga Min [{format_rupiah(min_lama)}]     : ").strip()
        min_baru = float(in_min) if in_min != "" else min_lama

        in_maks = input(f"Harga Maks [{format_rupiah(maks_lama)}]   : ").strip()
        maks_baru = float(in_maks) if in_maks != "" else maks_lama
    except ValueError:
        print("Error: Input angka tidak valid! Perubahan dibatalkan.")
        return

    catatan_baru = input("Tambah Catatan Baru (Enter jika tidak ada) : ").strip()

    if stok_baru == 0:
        status_stok_baru = "Habis"
    elif stok_baru <= batas_min_baru:
        status_stok_baru = "Menipis"
    else:
        status_stok_baru = "Aman"

    margin_baru = jual_baru - modal_baru

    print("\n--- Ringkasan Perubahan ---")
    print("SKU         :", sku_baru)
    print("Nama Produk :", nama_baru)
    print("Stok        :", stok_baru, f"({status_stok_baru})")
    print("Harga Modal :", format_rupiah(modal_baru))
    print("Harga Jual  :", format_rupiah(jual_baru))
    print("Margin      :", format_rupiah(margin_baru))

    konfirmasi = input("\nSimpan perubahan? (y/n) : ").strip().lower()
    if konfirmasi != "y":
        print("Perubahan dibatalkan.")
        return

    try:
        with closing(get_connection()) as conn, conn:
            conn.execute("""
                UPDATE produk
                SET sku = ?, nama_produk = ?, stok = ?, batas_stok_min = ?, status_stok = ?,
                    harga_modal = ?, harga_jual = ?, harga_min = ?, harga_maks = ?,
                    margin = ?, lead_time = ?
                WHERE id_produk = ?
            """, (
                sku_baru, nama_baru, stok_baru, batas_min_baru, status_stok_baru,
                modal_baru, jual_baru, min_baru, maks_baru, margin_baru, lead_baru, id_produk
            ))

            waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if jual_baru != jual_lama:
                conn.execute("""
                    INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
                    VALUES (?, ?, ?, ?, ?, 'manual')
                """, (id_pengguna, id_produk, jual_lama, jual_baru, waktu))

            if catatan_baru != "":
                conn.execute("""
                    INSERT INTO catatan (id_produk, tanggal_catatan, isi_catatan)
                    VALUES (?, ?, ?)
                """, (id_produk, waktu, catatan_baru))

            print(f"Produk '{nama_baru}' berhasil diperbarui!")
    except sqlite3.IntegrityError:
        print(f"Error: SKU '{sku_baru}' sudah digunakan oleh produk lain!")


def main(id_pengguna=1):
    init_db()
    while True:
        print("\n=== MENU MANAGE PRODUK ===")
        print("1. Lihat Daftar Produk")
        print("2. Tambah Produk")
        print("3. Hapus Produk")
        print("4. Edit Produk")
        print("5. Keluar")
        menu_manage_produk = input("Masukan pilihan menu dengan angka : ").strip()

        if menu_manage_produk == "1":
            lihat_produk()
        elif menu_manage_produk == "2":
            while True:
                tambah_produk(id_pengguna)
                ulang = input("\nTambah produk lagi? (y/n): ").strip().lower()
                if ulang != "y":
                    break
        elif menu_manage_produk == "3":
            while True:
                hapus_produk()
                ulang = input("\nHapus produk lagi? (y/n): ").strip().lower()
                if ulang != "y":
                    break
        elif menu_manage_produk == "4":
            while True:
                edit_produk(id_pengguna)
                ulang = input("\nEdit produk lagi? (y/n): ").strip().lower()
                if ulang != "y":
                    break
        elif menu_manage_produk == "5":
            print("Keluar dari manage produk")
            break
        else:
            print("masukan tidak valid")