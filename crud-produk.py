from datetime import datetime
from database import get_connection, init_db

def tambah_produk():
    print("\n=== TAMBAH PRODUK BARU ===")

    # 1. Input data produk
    sku = input("SKU Produk          : ").strip().upper()
    nama_produk = input("Nama Produk         : ").strip()
    
    # Validasi sederhana agar SKU dan Nama tidak kosong
    if sku == "" or nama_produk == "":
        print("Error: SKU dan Nama Produk wajib diisi!")
        return

    stok = int(input("Stok Awal           : "))
    batas_stok_min = int(input("Batas Stok Minimum  : "))
    lead_time = int(input("Lead Time (hari)    : "))
    
    harga_modal = float(input("Harga Modal (Rp)    : "))
    harga_jual = float(input("Harga Jual (Rp)     : "))

    # Input opsional (jika kosong diisi None)
    input_min = input("Harga Minimum (Enter jika kosong)  : ").strip()
    harga_min = float(input_min) if input_min != "" else None

    input_maks = input("Harga Maksimum (Enter jika kosong) : ").strip()
    harga_maks = float(input_maks) if input_maks != "" else None

    catatan = input("Catatan Produk (Enter jika kosong) : ").strip()

    # 2. Hitung status stok & margin otomatis
    if stok == 0:
        status_stok = "Habis"
    elif stok <= batas_stok_min:
        status_stok = "Menipis"
    else:
        status_stok = "Aman"

    margin = harga_jual - harga_modal

    # 3. Tampilkan ringkasan sebelum disimpan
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

    # 4. Simpan ke database
    conn = get_connection()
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

    # Ambil ID produk yang baru saja tersimpan
    id_produk_baru = cursor.lastrowid

    # Simpan catatan jika diisi
    if catatan != "":
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO catatan (id_produk, tanggal_catatan, isi_catatan)
            VALUES (?, ?, ?)
        """, (id_produk_baru, waktu, catatan))

    conn.commit()
    conn.close()
    print("Berhasil! Produk tersimpan dengan ID:", id_produk_baru)

def hapus_produk():
    print("\n=== HAPUS PRODUK YANG SUDAH ADA ===")
    sku = input("Masukan kode SKU produk : ").strip().upper()

    conn =  get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id_produk, nama_produk FROM produk WHERE sku = ?", (sku,))
    produk = cursor.fetchone()

    if not produk:
        print(f"Produk dengan SKU {sku} tidak ada")
        conn.close()
        return

    id_produk, nama_produk = produk
    konfirmasi = (
        input(f"Yakin akan menghapus '{nama_produk}' (SKU: {sku})? (y/n)")
        .strip()
        .lower()
    )

    if konfirmasi == "y":
            cursor.execute("DELETE FROM catatan WHERE id_produk = ?", (id_produk,))
            cursor.execute("DELETE FROM produk WHERE id_produk = ?", (id_produk,))
            conn.commit()
            print(f"Produk '{nama_produk}' berhasil dihapus.")
    else:
        print("Penghapusan dibatalkan.")
    conn.close()

# Jalankan program
init_db()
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
            ulang = input("\nHapus produk lagi? (y/n): ").lower()
            if ulang != "y":
                break
    elif menu_manage_produk == "4":
        print("Keluar dari manage produk")
        break
    else:
        print("masukan tidak valid")