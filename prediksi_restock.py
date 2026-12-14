from datetime import datetime, date, timedelta
from database import get_connection, init_db
from crud_produk import lihat_produk, cek_status_stok
from utils import clear, format_tanggal


def ambil_penjualan_mingguan(conn, id_produk):
    data = []
    label = []
    hari_ini = date.today()

    for w in range(2, -1, -1):
        akhir = hari_ini - timedelta(days=w * 7)
        awal = akhir - timedelta(days=6)
        row = conn.execute("""
            SELECT COALESCE(SUM(jumlah), 0)
            FROM penjualan
            WHERE id_produk = ? AND date(tanggal) BETWEEN ? AND ?
        """, (id_produk, awal.isoformat(), akhir.isoformat())).fetchone()
        data.append(row[0])
        label.append(f"{awal.strftime('%d/%m')} - {akhir.strftime('%d/%m')}")

    return data, label


def ambil_penjualan_bulanan(conn, id_produk):
    data = []
    label = []

    for m in range(2, -1, -1):
        row = conn.execute("""
            SELECT COALESCE(SUM(jumlah), 0), strftime('%Y-%m', 'now', 'localtime', ?)
            FROM penjualan
            WHERE id_produk = ? AND strftime('%Y-%m', tanggal) = strftime('%Y-%m', 'now', 'localtime', ?)
        """, (f"-{m} months", id_produk, f"-{m} months")).fetchone()
        data.append(row[0])
        label.append(row[1])

    return data, label


def hitung_moving_average(data, window=2):
    prediksi_list = []
    aktual_list = []

    for i in range(window, len(data)):
        prediksi_list.append(sum(data[i - window:i]) / window)
        aktual_list.append(data[i])

    prediksi_berikutnya = sum(data[-window:]) / window

    total_error = 0.0
    jumlah_valid = 0
    for aktual, pred in zip(aktual_list, prediksi_list):
        if aktual > 0:
            total_error += abs(aktual - pred) / aktual
            jumlah_valid += 1

    mape = (total_error / jumlah_valid * 100) if jumlah_valid > 0 else 0.0
    return prediksi_berikutnya, round(mape, 2)


def hitung_exponential_smoothing(data, alpha=0.3):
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
            FROM produk WHERE sku = ? AND status_arsip = 0
        """, (sku,)).fetchone()
    conn.close()

    if not produk:
        print(f"Produk aktif dengan SKU '{sku}' tidak ditemukan.")
        return

    id_produk, nama_produk, stok, batas_min, lead_time = produk
    batas_min = batas_min or 0
    lead_time = lead_time if (lead_time and lead_time > 0) else 3

    print("\nPilih Jenis Periode:")
    print("1. 3 Periode Mingguan")
    print("2. 3 Periode Bulanan")
    pilih_periode = input("Masukkan pilihan (1/2): ").strip()

    if pilih_periode == "1":
        jenis_periode = "Mingguan"
        satuan = "minggu"
        jumlah_hari_periode = 7
    elif pilih_periode == "2":
        jenis_periode = "Bulanan"
        satuan = "bulan"
        jumlah_hari_periode = 30
    else:
        print("Error: Pilihan harus 1 atau 2!")
        return

    conn = get_connection()
    with conn:
        if jenis_periode == "Mingguan":
            data_periode, label_periode = ambil_penjualan_mingguan(conn, id_produk)
        else:
            data_periode, label_periode = ambil_penjualan_bulanan(conn, id_produk)

        hari_ini = date.today().isoformat()
        event_aktif = conn.execute("""
            SELECT id_event, nama_event, faktor_penyesuaian
            FROM event WHERE tanggal_mulai <= ? AND tanggal_selesai >= ?
        """, (hari_ini, hari_ini)).fetchall()
    conn.close()

    # Asumsi SKPL (2.7): prediksi hanya dibuat kalau ada data minimal 3 periode.
    periode_terisi = 0
    for jumlah in data_periode:
        if jumlah > 0:
            periode_terisi += 1
    if periode_terisi < 3:
        print(f"\nInfo: Prediksi butuh data penjualan di 3 {satuan} terakhir.")
        print(f"'{nama_produk}' baru punya data di {periode_terisi} dari 3 {satuan}.")
        return

    ma_hasil, mape_ma = hitung_moving_average(data_periode, window=2)
    es_hasil, mape_es = hitung_exponential_smoothing(data_periode, alpha=0.3)

    print(f"\nProduk        : {nama_produk} ({sku})")
    print(f"Stok Saat Ini : {stok} unit | Batas Min: {batas_min} unit | Lead Time: {lead_time} hari")

    # Peringatan stok kritis (SKPL 1.4.2): stok habis atau sudah di bawah batas minimum
    if cek_status_stok(stok, batas_min) in ("Habis", "Menipis"):
        print("\n*** PERINGATAN: STOK KRITIS! Stok sudah di bawah/sama dengan batas minimum. ***")
    print(f"\nData Penjualan 3 {jenis_periode}:")
    for i, (lbl, jml) in enumerate(zip(label_periode, data_periode), start=1):
        print(f"  Periode {i} ({lbl}) : {jml} unit")

    print("\n--- Perbandingan Metode & MAPE ---")
    print(f"1. Moving Average (2 {satuan})       : {ma_hasil:.2f} unit/{satuan} | MAPE: {mape_ma:.2f}%")
    print(f"2. Exponential Smoothing (a=0.3) : {es_hasil:.2f} unit/{satuan} | MAPE: {mape_es:.2f}%")

    saran_metode = "Moving Average" if mape_ma <= mape_es else "Exponential Smoothing"
    print(f"Saran Metode Terbaik : {saran_metode}")

    pilih_metode = input("\nPilih metode (1 = MA, 2 = ES, Enter = otomatis): ").strip()
    if pilih_metode == "1":
        metode, hasil_dasar, mape_pilih = "Moving Average", ma_hasil, mape_ma
    elif pilih_metode == "2":
        metode, hasil_dasar, mape_pilih = "Exponential Smoothing", es_hasil, mape_es
    else:
        metode = saran_metode
        hasil_dasar = ma_hasil if saran_metode == "Moving Average" else es_hasil
        mape_pilih = mape_ma if saran_metode == "Moving Average" else mape_es

    faktor_event = 1.0
    nama_events = []
    for _, nama_ev, faktor_ev in event_aktif:
        faktor_event *= faktor_ev
        nama_events.append(nama_ev)

    info_event = ", ".join(nama_events) if nama_events else "Tidak ada"

    prediksi_akhir = round(hasil_dasar * faktor_event)
    permintaan_harian = (hasil_dasar * faktor_event) / jumlah_hari_periode

    rop = round((permintaan_harian * lead_time) + batas_min)
    target_stok = round(rop + (permintaan_harian * jumlah_hari_periode))
    jumlah_restock = max(0, target_stok - stok)

    hari_menuju_rop = int((stok - rop) / permintaan_harian) if (permintaan_harian > 0 and stok > rop) else 0
    tanggal_restock = (date.today() + timedelta(days=hari_menuju_rop)).isoformat()
    status_stok = "PERLU RESTOCK SEGERA" if stok <= rop else "STOK MASIH AMAN"

    print("\n--- Hasil Prediksi & Rekomendasi Restock ---")
    print(f"Periode Prediksi      : {jenis_periode}")
    print(f"Metode Terpilih       : {metode} (MAPE: {mape_pilih:.2f}%)")
    print(f"Event Aktif           : {info_event} ({faktor_event:.2f}x)")
    print(f"Prediksi Permintaan   : {prediksi_akhir} unit/{satuan}")
    print(f"Titik Pemesanan (ROP) : {rop} unit")
    print(f"Status Stok           : {status_stok} (Stok: {stok} unit)")
    print(f"Tanggal Restock       : {format_tanggal(tanggal_restock)}")
    print(f"Saran Jumlah Restock  : {jumlah_restock} unit")

    if input("\nSimpan hasil prediksi ke database? (y/n): ").strip().lower() != "y":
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
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Belum Dijalankan')
        """, (
            id_produk, waktu, tanggal_periode, jenis_periode,
            metode, prediksi_akhir, mape_pilih, tanggal_restock, jumlah_restock
        ))

        id_prediksi_baru = cursor.lastrowid
        for id_ev, _, _ in event_aktif:
            cursor.execute("INSERT INTO prediksi_event (id_prediksi, id_event) VALUES (?, ?)", (id_prediksi_baru, id_ev))
    conn.close()
    print("Berhasil! Prediksi tersimpan.")


def tandai_prediksi_dijalankan(id_pengguna=1):
    print("\n=== RIWAYAT PREDIKSI & TANDAI DIJALANKAN ===")
    conn = get_connection()
    with conn:
        data = conn.execute("""
            SELECT pr.id_prediksi, p.sku, p.nama_produk, pr.periode, pr.metode,
                   pr.nilai_prediksi, pr.akurasi_mape, pr.tanggal_restock,
                   pr.jumlah_restock, pr.status_restock, pr.tanggal_dijalankan
            FROM prediksi pr
            JOIN produk p ON p.id_produk = pr.id_produk
            ORDER BY pr.id_prediksi DESC
        """).fetchall()
    conn.close()

    if not data:
        print("Belum ada riwayat prediksi.")
        return

    for row in data:
        id_pr, sku, nama, periode, metode, nilai, mape, tgl_restock, restock, status, tgl = row
        print(
            f"[ID: {id_pr}] {tgl} | {sku} - {nama} | {periode or '-'} | {metode} (MAPE {mape}%) | "
            f"Prediksi: {int(nilai)} | Tgl Restock: {format_tanggal(tgl_restock)} | Jumlah: {restock} | Status: {status or 'Belum Dijalankan'}"
        )

    in_id = input("\nMasukkan ID Prediksi yang ditandai dijalankan (Enter untuk batal): ").strip()
    if in_id == "":
        return

    try:
        id_pilih = int(in_id)
    except ValueError:
        print("Error: ID harus berupa angka!")
        return

    conn = get_connection()
    with conn:
        cek = conn.execute("SELECT status_restock FROM prediksi WHERE id_prediksi = ?", (id_pilih,)).fetchone()
        if not cek:
            print("ID Prediksi tidak ditemukan.")
        elif cek[0] == "Sudah Dijalankan":
            print("Info: Prediksi ini sudah ditandai dijalankan sebelumnya.")
        else:
            conn.execute("UPDATE prediksi SET status_restock = 'Sudah Dijalankan' WHERE id_prediksi = ?", (id_pilih,))
            print(f"Berhasil! Prediksi ID {id_pilih} ditandai 'Sudah Dijalankan'.")
    conn.close()


def menu_prediksi_restock(id_pengguna=1):
    init_db()
    while True:
        print("\n=== MENU PREDIKSI PERMINTAAN & RESTOCK ===")
        print("1. Hitung Prediksi Permintaan & Saran Restock")
        print("2. Lihat Riwayat Prediksi & Tandai Dijalankan")
        print("0. Kembali")
        pilihan = input("Masukkan pilihan menu : ").strip()

        if pilihan == "1":
            jalankan_prediksi_restock(id_pengguna)
        elif pilihan == "2":
            tandai_prediksi_dijalankan(id_pengguna)
        elif pilihan == "0":
            break
        else:
            print("Masukan tidak valid.")