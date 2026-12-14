from datetime import datetime, date, timedelta
from database import get_connection, init_db
from crud_produk import lihat_produk
from utils import clear


def ambil_penjualan_harian(conn, id_produk, jumlah_hari=14):
    data_harian = []
    for i in range(jumlah_hari - 1, -1, -1):
        row = conn.execute("""
            SELECT COALESCE(SUM(jumlah), 0)
            FROM penjualan
            WHERE id_produk = ?
              AND date(tanggal) = date('now', 'localtime', ?)
        """, (id_produk, f"-{i} days")).fetchone()
        data_harian.append(row[0])
    return data_harian


def hitung_moving_average(data, window=3):
    if len(data) < window + 1:
        rata = sum(data) / len(data) if data else 0
        return rata, 0.0

    prediksi_list = []
    aktual_list = []

    for i in range(window, len(data)):
        rata = sum(data[i - window:i]) / window
        prediksi_list.append(rata)
        aktual_list.append(data[i])

    prediksi_besok = sum(data[-window:]) / window

    total_error = 0.0
    jumlah_valid = 0
    for aktual, pred in zip(aktual_list, prediksi_list):
        if aktual > 0:
            total_error += abs(aktual - pred) / aktual
            jumlah_valid += 1

    mape = (total_error / jumlah_valid * 100) if jumlah_valid > 0 else 0.0
    return prediksi_besok, round(mape, 2)


def hitung_exponential_smoothing(data, alpha=0.3):
    if not data:
        return 0.0, 0.0

    pred = float(data[0])
    total_error = 0.0
    jumlah_valid = 0

    for i in range(1, len(data)):
        aktual = data[i]
        if aktual > 0:
            total_error += abs(aktual - pred) / aktual
            jumlah_valid += 1
        pred = (alpha * aktual) + ((1 - alpha) * pred)

    mape = (total_error / jumlah_valid * 100) if jumlah_valid > 0 else 0.0
    return pred, round(mape, 2)


def jalankan_prediksi_restock(id_pengguna=1):
    clear()
    print("\n=== PREDIKSI PERMINTAAN & REKOMENDASI RESTOCK ===")
    lihat_produk()

    sku = input("\nMasukkan kode SKU produk : ").strip().upper()
    if sku == "":
        print("Error: SKU tidak boleh kosong!")
        return

    conn = get_connection()
    with conn:
        produk = conn.execute("""
            SELECT id_produk, nama_produk, stok, batas_stok_min, lead_time
            FROM produk
            WHERE sku = ? AND status_arsip = 0
        """, (sku,)).fetchone()
    conn.close()

    if not produk:
        print(f"Produk aktif dengan SKU '{sku}' tidak ditemukan.")
        return

    id_produk, nama_produk, stok, batas_min, lead_time = produk
    batas_min = batas_min if batas_min is not None else 0
    lead_time = lead_time if (lead_time is not None and lead_time > 0) else 3

    conn = get_connection()
    with conn:
        data_harian = ambil_penjualan_harian(conn, id_produk, jumlah_hari=14)

        hari_ini = date.today().isoformat()
        event_aktif = conn.execute("""
            SELECT id_event, nama_event, faktor_penyesuaian
            FROM event
            WHERE tanggal_mulai <= ? AND tanggal_selesai >= ?
        """, (hari_ini, hari_ini)).fetchall()
    conn.close()

    if sum(data_harian) == 0:
        print(f"\nInfo: Belum ada data penjualan 14 hari terakhir untuk '{nama_produk}'.")
        print("Catat transaksi penjualan terlebih dahulu agar prediksi bisa dihitung.")
        return

    ma_harian, mape_ma = hitung_moving_average(data_harian, window=3)
    es_harian, mape_es = hitung_exponential_smoothing(data_harian, alpha=0.3)

    print(f"\nProduk          : {nama_produk} ({sku})")
    print(f"Stok Saat Ini   : {stok} unit | Batas Min: {batas_min} unit | Lead Time: {lead_time} hari")
    print(f"Total Terjual   : {sum(data_harian)} unit (14 hari terakhir)")
    print("\n--- Perbandingan Metode Peramalan & Akurasi (MAPE) ---")
    print(f"1. Moving Average (3 Hari)        : {ma_harian:.2f} unit/hari | MAPE: {mape_ma:.2f}%")
    print(f"2. Exponential Smoothing (a=0.3)  : {es_harian:.2f} unit/hari | MAPE: {mape_es:.2f}%")

    saran_metode = "Moving Average" if mape_ma <= mape_es else "Exponential Smoothing"
    print(f"Metode Paling Akurat (MAPE terkecil): {saran_metode}")

    pilih_metode = input("\nPilih metode (1 = Moving Average, 2 = Exponential Smoothing, Enter = otomatis): ").strip()
    if pilih_metode == "1":
        metode = "Moving Average"
        permintaan_harian = ma_harian
        mape_terpilih = mape_ma
    elif pilih_metode == "2":
        metode = "Exponential Smoothing"
        permintaan_harian = es_harian
        mape_terpilih = mape_es
    else:
        metode = saran_metode
        permintaan_harian = ma_harian if saran_metode == "Moving Average" else es_harian
        mape_terpilih = mape_ma if saran_metode == "Moving Average" else mape_es

    faktor_event = 1.0
    daftar_nama_event = []
    for id_ev, nama_ev, faktor_ev in event_aktif:
        faktor_event *= faktor_ev
        daftar_nama_event.append(nama_ev)

    info_event = ", ".join(daftar_nama_event) if daftar_nama_event else "Tidak ada"

    permintaan_harian_akhir = permintaan_harian * faktor_event
    prediksi_30_hari = round(permintaan_harian_akhir * 30)

    reorder_point = round((permintaan_harian_akhir * lead_time) + batas_min)
    target_stok = round(reorder_point + (permintaan_harian_akhir * 14))
    jumlah_restock = max(0, target_stok - stok)

    if permintaan_harian_akhir > 0 and stok > reorder_point:
        hari_menuju_rop = int((stok - reorder_point) / permintaan_harian_akhir)
    else:
        hari_menuju_rop = 0

    tanggal_restock = (date.today() + timedelta(days=hari_menuju_rop)).isoformat()
    status_kondisi = "PERLU RESTOCK SEGERA" if stok <= reorder_point else "STOK MASIH AMAN"

    print("\n--- Hasil Prediksi & Rekomendasi Restock ---")
    print(f"Metode Terpilih        : {metode} (MAPE: {mape_terpilih:.2f}%)")
    print(f"Event Aktif            : {info_event} ({faktor_event:.2f}x)")
    print(f"Prediksi Harian        : {permintaan_harian_akhir:.2f} unit/hari")
    print(f"Prediksi 30 Hari       : {prediksi_30_hari} unit")
    print(f"Titik Pemesanan (ROP)  : {reorder_point} unit")
    print(f"Status Stok            : {status_kondisi} (Stok: {stok} unit)")
    print(f"Tanggal Restock        : {tanggal_restock}")
    print(f"Saran Jumlah Restock   : {jumlah_restock} unit")

    if input("\nSimpan hasil prediksi ini ke database? (y/n): ").strip().lower() != "y":
        print("Hasil prediksi tidak disimpan.")
        return

    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tanggal_periode = date.today().strftime("%Y-%m")

    conn = get_connection()
    with conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO prediksi (
                id_produk, tanggal_dijalankan, tanggal_periode, periode,
                metode, nilai_prediksi, akurasi_mape, tanggal_restock,
                jumlah_restock, status_restock
            ) VALUES (?, ?, ?, '30 Hari', ?, ?, ?, ?, ?, 'Belum Dijalankan')
        """, (
            id_produk, waktu, tanggal_periode,
            metode, prediksi_30_hari, mape_terpilih, tanggal_restock, jumlah_restock
        ))

        id_prediksi_baru = cursor.lastrowid
        for id_ev, _, _ in event_aktif:
            cursor.execute("""
                INSERT INTO prediksi_event (id_prediksi, id_event)
                VALUES (?, ?)
            """, (id_prediksi_baru, id_ev))
    conn.close()
    print("Berhasil! Prediksi tersimpan dan siap dipakai oleh modul Rekomendasi Harga.")


def tandai_prediksi_dijalankan(id_pengguna=1):
    print("\n=== DAFTAR PREDIKSI & TANDAI RESTOCK DIJALANKAN ===")
    conn = get_connection()
    with conn:
        data = conn.execute("""
            SELECT pr.id_prediksi, p.sku, p.nama_produk, pr.metode,
                   pr.nilai_prediksi, pr.akurasi_mape, pr.tanggal_restock,
                   pr.jumlah_restock, pr.status_restock, pr.tanggal_dijalankan
            FROM prediksi pr
            JOIN produk p ON p.id_produk = pr.id_produk
            ORDER BY pr.id_prediksi DESC
        """).fetchall()
    conn.close()

    if not data:
        print("Belum ada riwayat prediksi yang tersimpan.")
        return

    for row in data:
        (id_pr, sku, nama, metode, nilai, mape, tgl_restock, restock, status_restock, tgl) = row
        status_tampil = status_restock or "Belum Dijalankan"
        print(
            f"[ID: {id_pr}] {tgl} | {sku} - {nama} | {metode} (MAPE {mape}%) | "
            f"Prediksi: {int(nilai)} | Tgl Restock: {tgl_restock} | Jumlah: {restock} | Status: {status_tampil}"
        )

    in_id = input("\nMasukkan ID Prediksi yang akan ditandai dijalankan (Enter untuk batal): ").strip()
    if in_id == "":
        return

    try:
        id_pilih = int(in_id)
    except ValueError:
        print("Error: ID Prediksi harus berupa angka!")
        return

    conn = get_connection()
    with conn:
        cek = conn.execute("""
            SELECT id_prediksi, status_restock
            FROM prediksi WHERE id_prediksi = ?
        """, (id_pilih,)).fetchone()

        if not cek:
            print("ID Prediksi tidak ditemukan.")
        elif cek[1] == "Sudah Dijalankan":
            print("Info: Prediksi ini sudah pernah ditandai dijalankan sebelumnya.")
        else:
            conn.execute("""
                UPDATE prediksi
                SET status_restock = 'Sudah Dijalankan'
                WHERE id_prediksi = ?
            """, (id_pilih,))
            print(f"Berhasil! Prediksi ID {id_pilih} ditandai 'Sudah Dijalankan'.")
    conn.close()


def menu_prediksi_restock(id_pengguna=1):
    init_db()
    while True:
        print("\n=== MENU PREDIKSI PERMINTAAN & RESTOCK ===")
        print("1. Hitung Prediksi Permintaan & Saran Restock")
        print("2. Lihat Riwayat Prediksi & Tandai Dijalankan")
        print("0. Kembali")
        pilihan = input("Masukkan pilihan menu dengan angka : ").strip()

        if pilihan == "1":
            jalankan_prediksi_restock(id_pengguna)
        elif pilihan == "2":
            tandai_prediksi_dijalankan(id_pengguna)
        elif pilihan == "0":
            print("Kembali ke menu utama.")
            break
        else:
            print("Masukan tidak valid.")