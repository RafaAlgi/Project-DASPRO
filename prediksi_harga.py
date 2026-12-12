from datetime import datetime
from database import get_connection, init_db
from crud_produk import lihat_produk

def prediksi_harga(id_pengguna=1):
    print("\n=== PREDIKSI HARGA PRODUK ===")
    sku = input("Masukkan kode SKU produk : ").strip().upper()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id_produk, nama_produk, stok, batas_stok_min,
                harga_modal, harga_jual, harga_min, harga_maks
        FROM produk WHERE sku = ? AND status_arsip = 0
    """, (sku,))
    produk = cursor.fetchone()

    if not produk:
        print(f"Produk dengan SKU '{sku}' tidak ditemukan.")
        conn.close()
        return

    (id_produk, nama_produk, stok, batas_stok_min,
    harga_modal, harga_jual, harga_min, harga_maks) = produk

    # Hitung total terjual 30 hari terakhir
    cursor.execute("""
        SELECT SUM(jumlah) FROM penjualan
        WHERE id_produk = ? AND date(tanggal) >= date('now', '-30 days')
    """, (id_produk,))
    hasil_jual = cursor.fetchone()[0]
    total_terjual = hasil_jual if hasil_jual is not None else 0

    # Aturan penyesuaian harga sederhana
    if stok <= batas_stok_min or total_terjual >= 50:
        persentase = 5.0
        keterangan = "Stok menipis / permintaan tinggi (Naik 5%)"
    elif total_terjual <= 10 and stok > batas_stok_min:
        persentase = -5.0
        keterangan = "Penjualan sepi & stok banyak (Turun 5%)"
    else:
        persentase = 0.0
        keterangan = "Penjualan normal (Harga tetap)"

    harga_saran = harga_jual + (harga_jual * persentase / 100)

    # Jaga agar harga saran tidak lewat batas min dan maks
    if harga_min is not None and harga_saran < harga_min:
        harga_saran = harga_min
    if harga_maks is not None and harga_saran > harga_maks:
        harga_saran = harga_maks

    harga_saran = round(harga_saran)

    print("\n--- Hasil Prediksi Harga ---")
    print("Nama Produk      :", nama_produk)
    print("Stok Saat Ini    :", stok)
    print("Terjual (30 hr)  :", total_terjual)
    print("Harga Jual Lama  : Rp", harga_jual)
    print("Keterangan       :", keterangan)
    print("Harga Saran Baru : Rp", harga_saran)

    konfirmasi = input("\nTerapkan harga baru ini? (y/n): ").strip().lower()
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if konfirmasi == "y":
        margin_baru = harga_saran - harga_modal
        cursor.execute("""
            UPDATE produk SET harga_jual = ?, margin = ?
            WHERE id_produk = ?
        """, (harga_saran, margin_baru, id_produk))

        cursor.execute("""
            INSERT INTO rekomendasi_harga (id_produk, harga_saran, persentase, tanggal, status)
            VALUES (?, ?, ?, ?, 'Diterapkan')
        """, (id_produk, harga_saran, persentase, waktu))

        cursor.execute("""
            INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
            VALUES (?, ?, ?, ?, ?, 'rekomendasi')
        """, (id_pengguna, id_produk, harga_jual, harga_saran, waktu))

        conn.commit()
        print("Berhasil! Harga jual produk sudah diperbarui.")
    else:
        cursor.execute("""
            INSERT INTO rekomendasi_harga (id_produk, harga_saran, persentase, tanggal, status)
            VALUES (?, ?, ?, ?, 'Ditolak')
        """, (id_produk, harga_saran, persentase, waktu))
        conn.commit()
        print("Harga tidak diubah, rekomendasi tetap dicatat.")

    conn.close()
def menu_prediksi_harga(id_pengguna=1):
    init_db()
    while True:
        print("\n === PRODUK DALAM TABEL SAAT INI === ")
        lihat_produk()
        print("\n === MENU PREDIKSI HARGA === ")
        print("1. Cek Prediksi Harga")
        print("2. Keluar")
        menu = input("Masukan pilihan menu dengan angka : ").strip()

        if menu == "1":
            while True:
                prediksi_harga(id_pengguna)
                ulang = input("\nCek produk lain? (y/n): ").lower()
                if ulang != "y":
                    break
        elif menu == "2":
            print("Keluar dari prediksi harga")
            break
        else:
            print("masukan tidak valid")