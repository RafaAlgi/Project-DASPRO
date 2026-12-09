import csv
import os
from datetime import datetime

FILE_PRODUK = "tb_produk.csv"
FILE_CATATAN = "tb_catatan.csv"

HEADER_PRODUK = [
    "id_produk", "sku", "nama_produk", "stok", "batas_stok_min", "status_stok",
    "harga_modal", "harga_jual", "harga_min", "harga_maks", "margin", "lead_time" ,"status_arsip"
] 

HEADER_CATATAN = ["id_catatan", "id_produk", "tanggal_catatan", "isi_catatan"]
def init_csv():
    if not os.path.exists(FILE_PRODUK):
        with open(FILE_PRODUK, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(HEADER_PRODUK)

    if not os.path.exists(FILE_CATATAN):
        with open(FILE_CATATAN, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(HEADER_CATATAN)

def baca_csv(nama_file):
    data = []
    with open(nama_file, "r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)  # Lewati baris header
        for baris in reader:
            data.append(baris)
    return data

def simpan_csv(nama_file, header, data):
    with open(nama_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(data)

def tambah_produk():
    print("\n=== TAMBAH PRODUK BARU ===")

    sku = input("SKU Produk          : ").strip().upper()
    nama_produk = input("Nama Produk         : ").strip()
    if sku == "" or nama_produk == "":
        print("Error: SKU dan Nama Produk wajib diisi!")
        return

    stok = int(input("Stok Awal           : "))
    batas_stok_min = int(input("Batas Stok Minimum  : "))
    lead_time = int(input("Lead Time (hari)    : "))
    
    harga_modal = float(input("Harga Modal (Rp)    : "))
    harga_jual = float(input("Harga Jual (Rp)     : "))

    input_min = input("Harga Minimum (Enter jika kosong)  : ").strip()
    harga_min = float(input_min) if input_min != "" else None

    input_maks = input("Harga Maksimum (Enter jika kosong) : ").strip()
    harga_maks = float(input_maks) if input_maks != "" else None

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

    konfirmasi = input("\nSimpan data ini? (y/n) : ").lower()
    if konfirmasi != "y":
        print("Data batal disimpan.")
        return

    data_produk = baca_csv(FILE_PRODUK)

    if len(data_produk) == 0:
        id_produk_baru = 1
    else:
        id_produk_baru = int(data_produk[-1][0]) + 1

    with open(FILE_PRODUK, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            id_produk_baru, sku, nama_produk, stok, batas_stok_min, status_stok,
            harga_modal, harga_jual, harga_min, harga_maks, margin, lead_time, 0
        ])

    if catatan != "":
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(FILE_CATATAN, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([id_produk_baru, waktu, catatan])

    print("Berhasil! Produk tersimpan dengan ID:", id_produk_baru)

def hapus_produk():
    print("\n=== HAPUS PRODUK YANG SUDAH ADA ===")
    sku = input("Masukan kode SKU produk : ").strip().upper()

    data_produk = baca_csv(FILE_PRODUK)
    produk_ditemukan = None

    for baris in data_produk:
        if baris[1] == sku:
            produk_ditemukan = baris
            break

    if not produk_ditemukan:
        print(f"Produk dengan SKU {sku} tidak ada")
        return

    id_produk = produk_ditemukan[0]
    nama_produk = produk_ditemukan[2]

    konfirmasi = (
        input(f"Yakin akan menghapus '{nama_produk}' (SKU: {sku})? (y/n) : ")
        .strip()
        .lower()
    )

    if konfirmasi == "y":
        data_baru = []
        for baris in data_produk:
            if baris[0] != id_produk:
                data_baru.append(baris)
        simpan_csv(FILE_PRODUK, HEADER_PRODUK, data_baru)

        data_catatan = baca_csv(FILE_CATATAN)
        catatan_baru = []
        for baris in data_catatan:
            if baris[0] != id_produk:
                data_baru.append(baris)
        simpan_csv(FILE_CATATAN, HEADER_CATATAN, catatan_baru)

        print(f"Produk {nama_produk} berhasil dihapus")
    else:
        print("Penghapusan dibatalkan.")

def edit_produk():
    print("\n=== EDIT PRODUK ===")
    sku_cari = input("Masukkan kode SKU produk yang akan diedit : ").strip().upper()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id_produk, sku, nama_produk, stok, batas_stok_min, 
            harga_modal, harga_jual, harga_min, harga_maks, lead_time
        FROM produk WHERE sku = ?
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

while True:
    print(" === MENU MANAGE PRODUK === ")
    print("1. Tambah Produk")
    print("2. Hapus Produk")
    print("3. Edit Produk")
    print("4. Keluar")
    menu_manage_produk = input("Masukan pilihan menu dengan angka : ").strip()

    if menu_manage_produk == "1":
        while True:
            tambah_produk()
            ulang = input("\nTambah produk lagi? (y/n): ").lower()
            if ulang != "y":
                break
    elif menu_manage_produk == "2":
        while True:
            hapus_produk()
            ulang = input("\nHapus produk lagi? (y/n): ").lower()
            if ulang != "y":
                break
    elif menu_manage_produk == "3":
        while True:
            edit_produk()
            ulang = input("\nEdit produk lagi? (y/n): ").lower()
            if ulang != "y":
                break
    elif menu_manage_produk == "4":
        print("Keluar dari manage produk")
        break
    else:
        print("masukan tidak valid")
