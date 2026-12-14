from datetime import datetime
from database import get_connection, init_db
from crud_produk import lihat_produk, cek_status_stok
from utils import clear, format_rupiah

try:
    from riwayat import riwayat_penjualan
except ImportError:
    riwayat_penjualan = None


def catat_penjualan(id_pengguna=1):
    """Mencatat transaksi penjualan"""
    clear()
    print("\n=== CATAT TRANSAKSI PENJUALAN ===")
    lihat_produk()

    keranjang = []

    while True:
        print("\n--- Tambah Item Penjualan ---")
        sku = input("Masukkan kode SKU produk (atau '0' untuk selesai) : ").strip().upper()
        if sku == "0":
            break
        if sku == "":
            print("Error: SKU tidak boleh kosong!")
            continue

        conn = get_connection()
        with conn:
            produk = conn.execute("""
                SELECT id_produk, nama_produk, stok, batas_stok_min, harga_jual
                FROM produk
                WHERE sku = ? AND status_arsip = 0
            """, (sku,)).fetchone()
        conn.close()

        if not produk:
            print(f"Produk aktif dengan SKU '{sku}' tidak ditemukan.")
            continue

        id_produk, nama_produk, stok_db, batas_min, harga_jual = produk

        if harga_jual is None or harga_jual <= 0:
            print(f"Error: Harga jual '{nama_produk}' belum diatur!")
            continue

        # Hitung sisa stok dikurangi jumlah yang sudah masuk keranjang
        sudah_diambil = 0
        for item in keranjang:
            if item["id_produk"] == id_produk:
                sudah_diambil += item["jumlah"]

        stok_tersedia = stok_db - sudah_diambil
        if stok_tersedia <= 0:
            print(f"Stok '{nama_produk}' habis!")
            continue

        print(f"Produk        : {nama_produk}")
        print(f"Harga Satuan  : {format_rupiah(harga_jual)}")
        print(f"Stok Tersedia : {stok_tersedia} unit")

        try:
            jumlah = int(input("Jumlah terjual : ").strip())
        except ValueError:
            print("Error: Jumlah terjual harus berupa angka bulat!")
            continue

        if jumlah <= 0:
            print("Error: Jumlah terjual minimal 1 unit!")
            continue
        if jumlah > stok_tersedia:
            print(f"Error: Stok tidak mencukupi! Maksimal: {stok_tersedia} unit.")
            continue

        subtotal = jumlah * harga_jual

        # Cek apakah SKU sudah ada di keranjang; jika ada, tambahkan jumlahnya
        item_ditemukan = False
        for item in keranjang:
            if item["id_produk"] == id_produk:
                item["jumlah"] += jumlah
                item["subtotal"] += subtotal
                item_ditemukan = True
                break

        if not item_ditemukan:
            keranjang.append({
                "id_produk": id_produk,
                "sku": sku,
                "nama_produk": nama_produk,
                "stok_awal": stok_db,
                "batas_min": batas_min or 0,
                "harga_satuan": harga_jual,
                "jumlah": jumlah,
                "subtotal": subtotal,
            })

        print(f"Ditambahkan: {nama_produk} x{jumlah} = {format_rupiah(subtotal)}")

        if input("Tambah item lain dalam transaksi ini? (y/n): ").strip().lower() != "y":
            break

    if not keranjang:
        print("\nTransaksi dibatalkan (tidak ada item yang dicatat).")
        return

    # Tampilkan ringkasan transaksi sebelum disimpan
    total_unit = 0
    total_bayar = 0
    print("\n--- Ringkasan Transaksi Penjualan ---")
    for item in keranjang:
        print(f"{item['sku']} | {item['nama_produk']} | {item['jumlah']} x {format_rupiah(item['harga_satuan'])} = {format_rupiah(item['subtotal'])}")
        total_unit += item["jumlah"]
        total_bayar += item["subtotal"]

    print("-" * 50)
    print(f"Total Item  : {total_unit} unit")
    print(f"Total Bayar : {format_rupiah(total_bayar)}")

    if input("\nSimpan transaksi penjualan ini? (y/n): ").strip().lower() != "y":
        print("Transaksi dibatalkan.")
        return

    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    with conn:
        for item in keranjang:
            # 1. Simpan ke tabel penjualan
            conn.execute("""
                INSERT INTO penjualan (id_pengguna, id_produk, tanggal, jumlah, harga_satuan, total)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                id_pengguna,
                item["id_produk"],
                waktu,
                item["jumlah"],
                item["harga_satuan"],
                item["subtotal"],
            ))

            # 2. Kurangi stok produk dan perbarui status_stok
            stok_baru = item["stok_awal"] - item["jumlah"]
            status_baru = cek_status_stok(stok_baru, item["batas_min"])
            conn.execute("""
                UPDATE produk
                SET stok = ?, status_stok = ?
                WHERE id_produk = ?
            """, (stok_baru, status_baru, item["id_produk"]))

            # 3. Catat ke tabel mutasi_stok untuk jejak audit
            conn.execute("""
                INSERT INTO mutasi_stok (id_pengguna, id_produk, jenis_mutasi, jumlah, selisih, tanggal, alasan)
                VALUES (?, ?, 'kurang', ?, ?, ?, ?)
            """, (
                id_pengguna,
                item["id_produk"],
                item["jumlah"],
                -item["jumlah"],
                waktu,
                f"Penjualan ({item['sku']})",
            ))
    conn.close()

    print(f"\nBerhasil! Transaksi sebesar {format_rupiah(total_bayar)} tersimpan.")
    print("Stok produk, mutasi stok, dasbor, dan data prediksi sudah diperbarui.")


def lihat_penjualan_hari_ini():
    print("\n=== RINGKASAN PENJUALAN HARI INI ===")
    conn = get_connection()
    with conn:
        data = conn.execute("""
            SELECT s.tanggal, p.sku, p.nama_produk, s.jumlah, s.harga_satuan, s.total
            FROM penjualan s
            JOIN produk p ON p.id_produk = s.id_produk
            WHERE date(s.tanggal) = date('now', 'localtime')
            ORDER BY s.id_penjualan DESC
        """).fetchall()
    conn.close()

    if not data:
        print("Belum ada transaksi penjualan hari ini.")
        return

    total_unit = 0
    total_pendapatan = 0
    for tgl, sku, nama, jumlah, harga, total in data:
        nilai_total = total if total is not None else (jumlah * harga)
        print(f"[{tgl}] {sku} - {nama} | {jumlah} x {format_rupiah(harga)} = {format_rupiah(nilai_total)}")
        total_unit += jumlah
        total_pendapatan += nilai_total

    print("-" * 50)
    print(f"Total Terjual Hari Ini    : {total_unit} unit")
    print(f"Total Pendapatan Hari Ini : {format_rupiah(total_pendapatan)}")


def menu_penjualan(id_pengguna=1):
    init_db()
    while True:
        print("\n=== MENU PENJUALAN ===")
        print("1. Catat Transaksi Penjualan")
        print("2. Lihat Ringkasan Penjualan Hari Ini")
        print("3. Lihat Semua Riwayat Penjualan")
        print("0. Kembali")
        pilihan = input("Masukkan pilihan menu dengan angka : ").strip()

        if pilihan == "1":
            while True:
                catat_penjualan(id_pengguna)
                if input("\nCatat transaksi penjualan lagi? (y/n): ").strip().lower() != "y":
                    break
        elif pilihan == "2":
            lihat_penjualan_hari_ini()
        elif pilihan == "3":
            if riwayat_penjualan is not None:
                riwayat_penjualan()
            else:
                lihat_penjualan_hari_ini()
                print("\n(Info: File riwayat.py lengkap akan aktif setelah branch digabung ke main.)")
        elif pilihan == "0":
            print("Kembali ke menu utama.")
            break
        else:
            print("Masukan tidak valid.")