from datetime import datetime
from database import get_connection, init_db
from utils import clear
import sqlite3


def lihat_produk():
    print("\n=== DAFTAR PRODUK ===")
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT sku, nama_produk, stok, status_stok, harga_jual
        FROM produk
        WHERE status_arsip = 0
    """)
    daftar_produk = cursor.fetchall()
    conn.close()

    if not daftar_produk:
        print("Belum ada data produk.")
        return

    for produk in daftar_produk:
        sku, nama, stok, status, harga_jual = produk
        print(f"SKU: {sku} | Nama: {nama} | Stok: {stok} ({status}) | Harga: Rp {harga_jual}")

def tambah_produk(id_pengguna=1):
    menu.clear()
    print("\n=== TAMBAH PRODUK BARU ===")

    sku = input("SKU Produk          : ").strip().upper()
    nama_produk = input("Nama Produk         : ").strip()

    if sku == "" or nama_produk == "":
        print("Error: SKU dan Nama Produk wajib diisi!")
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
    print("Harga Modal : Rp", harga_modal)
    print("Harga Jual  : Rp", harga_jual)
    print("Margin      : Rp", margin)

    konfirmasi = input("\nSimpan data ini? (y/n): ").lower()
    if konfirmasi != "y":
        print("Data batal disimpan.")
        return

    conn = get_connection()
    cursor = conn.cursor()

    try:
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

        # Catat harga awal ke tabel riwayat_harga
        cursor.execute("""
            INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
            VALUES (?, ?, ?, ?, ?, 'manual')
        """, (id_pengguna, id_produk_baru, harga_jual, harga_jual, waktu))

        if catatan != "":
            cursor.execute("""
                INSERT INTO catatan (id_produk, tanggal_catatan, isi_catatan)
                VALUES (?, ?, ?)
            """, (id_produk_baru, waktu, catatan))

        conn.commit()
        print("Berhasil! Produk tersimpan dengan ID:", id_produk_baru)
    except sqlite3.IntegrityError:
        print(f"Error: Produk dengan SKU '{sku}' sudah terdaftar!")
    finally:
        conn.close()

    print("Berhasil! Produk tersimpan dengan ID:", id_produk_baru)

def hapus_produk():
    print("\n=== HAPUS (ARSIPKAN) PRODUK ===")
    sku = input("Masukan kode SKU produk : ").strip().upper()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id_produk, nama_produk FROM produk
        WHERE sku = ? AND status_arsip = 0
    """, (sku,))
    produk = cursor.fetchone()

    if not produk:
        print(f"Produk aktif dengan SKU {sku} tidak ditemukan.")
        conn.close()
        return

    id_produk, nama_produk = produk
    konfirmasi = (
        input(f"Yakin akan menghapus '{nama_produk}' (SKU: {sku})? (y/n): ")
        .strip()
        .lower()
    )

    if konfirmasi == "y":
        cursor.execute("UPDATE produk SET status_arsip = 1 WHERE id_produk = ?", (id_produk,))
        conn.commit()
        print(f"Produk '{nama_produk}' berhasil dihapus dari daftar aktif.")
    else:
        print("Penghapusan dibatalkan.")
    conn.close()

def edit_produk(id_pengguna=1):
    print("\n=== EDIT PRODUK ===")
    sku_cari = input("Masukkan kode SKU produk yang akan diedit : ").strip().upper()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id_produk, sku, nama_produk, stok, batas_stok_min,
            harga_modal, harga_jual, harga_min, harga_maks, lead_time
        FROM produk WHERE sku = ? AND status_arsip = 0
    """, (sku_cari,))
    produk = cursor.fetchone()

    if not produk:
        print(f"Produk dengan SKU '{sku_cari}' tidak ditemukan.")
        conn.close()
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

        in_modal = input(f"Harga Modal [{modal_lama}]    : ").strip()
        modal_baru = float(in_modal) if in_modal != "" else modal_lama

        in_jual = input(f"Harga Jual [{jual_lama}]     : ").strip()
        jual_baru = float(in_jual) if in_jual != "" else jual_lama

        in_min = input(f"Harga Min [{min_lama}]       : ").strip()
        min_baru = float(in_min) if in_min != "" else min_lama

        in_maks = input(f"Harga Maks [{maks_lama}]      : ").strip()
        maks_baru = float(in_maks) if in_maks != "" else maks_lama
    except ValueError:
        print("Error: Input angka tidak valid! Perubahan dibatalkan.")
        conn.close()
        return

    catatan_baru = input("Tambah Catatan Baru (Enter jika tidak ada) : ").strip()

    # Hitung ulang status stok & margin otomatis berdasarkan data terbaru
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
    print("Harga Modal : Rp", modal_baru)
    print("Harga Jual  : Rp", jual_baru)
    print("Margin      : Rp", margin_baru)

    konfirmasi = input("\nSimpan perubahan? (y/n) : ").strip().lower()
    if konfirmasi != "y":
        print("Perubahan dibatalkan.")
        conn.close()
        return

    try:
        cursor.execute("""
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
            cursor.execute("""
                INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
                VALUES (?, ?, ?, ?, ?, 'manual')
            """, (id_pengguna, id_produk, jual_lama, jual_baru, waktu))

        if catatan_baru != "":
            waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO catatan (id_produk, tanggal_catatan, isi_catatan)
                VALUES (?, ?, ?)
            """, (id_produk, waktu, catatan_baru))

        conn.commit()
        print(f"Produk '{nama_baru}' berhasil diperbarui!")
    except sqlite3.IntegrityError:
        print(f"Error: SKU '{sku_baru}' sudah digunakan oleh produk lain!")
    finally:
        conn.close()

def main(id_pengguna=1):
    init_db()
    while True:
        print(" === MENU MANAGE PRODUK === ")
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
                ulang = input("\nTambah produk lagi? (y/n): ").lower()
                if ulang != "y":
                    break
        elif menu_manage_produk == "3":
            while True:
                hapus_produk()
                ulang = input("\nHapus produk lagi? (y/n): ").lower()
                if ulang != "y":
                    break
        elif menu_manage_produk == "4":
            while True:
                edit_produk(id_pengguna)
                ulang = input("\nEdit produk lagi? (y/n): ").lower()
                if ulang != "y":
                    break
        elif menu_manage_produk == "5":
            print("Keluar dari manage produk")
            break
        else:
            print("masukan tidak valid")