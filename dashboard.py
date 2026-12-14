import csv
from datetime import date, timedelta
from database import get_connection
from crud_produk import cek_status_stok
from utils import clear, format_rupiah, format_tanggal
from auth import akses_ditolak


# ---------- Fungsi bantu ----------
def status_dashboard(stok, batas_min):
    """Status stok versi SKPL: Aman / Waspada / Kritis."""
    status = cek_status_stok(stok, batas_min)   # Habis, Menipis, Waspada, atau Aman
    if status in ("Habis", "Menipis"):
        return "Kritis"
    return status                               # Waspada atau Aman


def gambar_bar(nilai, nilai_maks, lebar=30):
    """Membuat batang grafik dari karakter '#'."""
    if nilai_maks <= 0:
        return ""
    return "#" * round(nilai / nilai_maks * lebar)


# ---------- 1. Ringkasan ----------
def tampilkan_ringkasan():
    hari_ini = date.today().isoformat()
    bulan_ini = hari_ini[:7]

    conn = get_connection()
    produk = conn.execute("""
        SELECT COUNT(*), COALESCE(SUM(stok * harga_modal), 0)
        FROM produk WHERE status_arsip = 0
    """).fetchone()
    penjualan = conn.execute("""
        SELECT COUNT(*), COALESCE(SUM(total), 0)
        FROM penjualan WHERE tanggal LIKE ?
    """, (bulan_ini + "%",)).fetchone()
    event_aktif = conn.execute("""
        SELECT nama_event, faktor_penyesuaian FROM event
        WHERE tanggal_mulai <= ? AND tanggal_selesai >= ?
    """, (hari_ini, hari_ini)).fetchall()
    conn.close()

    print("\n=== RINGKASAN USAHA ===")
    print(f"Tanggal            : {format_tanggal(hari_ini)}")
    print(f"Produk aktif       : {produk[0]} SKU")
    print(f"Nilai aset (modal) : {format_rupiah(produk[1])}")
    print(f"Transaksi bulan ini: {penjualan[0]}x")
    print(f"Omzet bulan ini    : {format_rupiah(penjualan[1])}")

    print("\nEvent aktif hari ini:")
    if not event_aktif:
        print("- Tidak ada event aktif")
    for nama, faktor in event_aktif:
        print(f"- {nama} ({faktor}x)")


# ---------- 2. Status stok, harga, dan margin tiap produk ----------
def tampilkan_status_produk():
    conn = get_connection()
    data = conn.execute("""
        SELECT sku, nama_produk, stok, batas_stok_min, harga_jual, margin
        FROM produk WHERE status_arsip = 0
        ORDER BY stok ASC
    """).fetchall()
    conn.close()

    print("\n=== STATUS STOK, HARGA & MARGIN PRODUK ===")
    if not data:
        print("Belum ada data produk.")
        return

    print(f"{'SKU':<6} {'Produk':<24} {'Stok':>5} {'Min':>4} {'Status':<8} {'Harga Jual':>12} {'Margin':>10}")
    print("-" * 78)
    jumlah = {"Aman": 0, "Waspada": 0, "Kritis": 0}
    for sku, nama, stok, batas_min, harga_jual, margin in data:
        status = status_dashboard(stok, batas_min or 0)
        jumlah[status] += 1
        print(f"{sku:<6} {nama[:24]:<24} {stok:>5} {batas_min:>4} {status:<8} "
              f"{format_rupiah(harga_jual):>12} {format_rupiah(margin):>10}")
    print("-" * 78)
    print(f"Aman: {jumlah['Aman']} | Waspada: {jumlah['Waspada']} | Kritis: {jumlah['Kritis']}")


# ---------- 3. Grafik tren penjualan (8 minggu terakhir) ----------
def tampilkan_grafik_penjualan():
    print("\n=== GRAFIK TREN PENJUALAN (8 MINGGU TERAKHIR) ===")
    sku = input("SKU produk (Enter = semua produk) : ").strip().upper()

    conn = get_connection()
    id_produk = None
    if sku != "":
        produk = conn.execute("SELECT id_produk FROM produk WHERE sku = ?", (sku,)).fetchone()
        if not produk:
            print(f"Produk dengan SKU '{sku}' tidak ditemukan.")
            conn.close()
            return
        id_produk = produk[0]

    label = []
    data = []
    hari_ini = date.today()
    for w in range(7, -1, -1):          # dari 7 minggu lalu sampai minggu ini
        akhir = hari_ini - timedelta(days=w * 7)
        awal = akhir - timedelta(days=6)
        sql = "SELECT COALESCE(SUM(jumlah), 0) FROM penjualan WHERE date(tanggal) BETWEEN ? AND ?"
        param = [awal.isoformat(), akhir.isoformat()]
        if id_produk is not None:
            sql += " AND id_produk = ?"
            param.append(id_produk)
        data.append(conn.execute(sql, param).fetchone()[0])
        label.append(f"{awal.strftime('%d/%m')} - {akhir.strftime('%d/%m')}")
    conn.close()

    print(f"\nProduk: {sku or 'Semua'} (jumlah unit terjual per minggu)\n")
    terbesar = max(data)
    for lbl, jml in zip(label, data):
        print(f"{lbl} | {gambar_bar(jml, terbesar):<30} {jml}")


# ---------- 4. Grafik hasil prediksi ----------
def ambil_prediksi_terbaru():
    """Mengambil prediksi paling baru untuk tiap produk."""
    conn = get_connection()
    data = conn.execute("""
        SELECT p.sku, p.nama_produk, pr.periode, pr.metode, pr.nilai_prediksi,
               pr.akurasi_mape, pr.tanggal_restock, pr.jumlah_restock, pr.status_restock
        FROM prediksi pr
        JOIN produk p ON p.id_produk = pr.id_produk
        WHERE pr.id_prediksi IN (SELECT MAX(id_prediksi) FROM prediksi GROUP BY id_produk)
        ORDER BY pr.nilai_prediksi DESC
    """).fetchall()
    conn.close()
    return data


def tampilkan_grafik_prediksi():
    print("\n=== GRAFIK HASIL PREDIKSI PERMINTAAN (PREDIKSI TERBARU) ===")
    data = ambil_prediksi_terbaru()
    if not data:
        print("Belum ada hasil prediksi. Jalankan dulu menu Prediksi Restock.")
        return

    terbesar = max(baris[4] for baris in data)
    for sku, nama, periode, metode, nilai, mape, tgl_restock, jml_restock, status in data:
        print(f"{sku:<6} | {gambar_bar(nilai, terbesar):<30} {int(nilai)} unit ({periode})")
        print(f"       Metode: {metode} | Akurasi MAPE: {mape}%")


# ---------- 5. Ekspor laporan (CSV, bisa dibuka di Excel) ----------
def tulis_csv(nama_file, judul_kolom, baris):
    """Menulis data ke file CSV memakai with open."""
    with open(nama_file, "w", newline="", encoding="utf-8-sig") as file:
        penulis = csv.writer(file, delimiter=";")
        penulis.writerow(judul_kolom)   # baris pertama = judul kolom
        penulis.writerows(baris)        # baris berikutnya = data


def ekspor_laporan():
    print("\n=== EKSPOR LAPORAN (CSV / EXCEL) ===")
    tanggal = date.today().strftime("%d-%m-%Y")

    conn = get_connection()
    restock = conn.execute("""
        SELECT p.sku, p.nama_produk, pr.periode, pr.metode, pr.nilai_prediksi,
               pr.akurasi_mape, pr.tanggal_restock, pr.jumlah_restock, pr.status_restock
        FROM prediksi pr JOIN produk p ON p.id_produk = pr.id_produk
        ORDER BY pr.id_prediksi DESC
    """).fetchall()
    harga = conn.execute("""
        SELECT p.sku, p.nama_produk, p.harga_jual, r.harga_saran,
               r.persentase, r.tanggal, r.status
        FROM rekomendasi_harga r JOIN produk p ON p.id_produk = r.id_produk
        ORDER BY r.id_rekomendasi DESC
    """).fetchall()
    conn.close()

    file_restock = f"laporan_restock_{tanggal}.csv"
    file_harga = f"laporan_harga_{tanggal}.csv"

    try:
        tulis_csv(file_restock,
                  ["SKU", "Produk", "Periode", "Metode", "Prediksi", "MAPE (%)",
                   "Tanggal Restock", "Jumlah Restock", "Status"],
                  restock)
        tulis_csv(file_harga,
                  ["SKU", "Produk", "Harga Jual Kini", "Harga Saran",
                   "Persen (%)", "Tanggal", "Status"],
                  harga)
    except PermissionError:
        print("Error: File sedang dibuka di Excel. Tutup dulu filenya lalu coba lagi.")
        return

    print(f"Berhasil! {len(restock)} baris disimpan di '{file_restock}'.")
    print(f"Berhasil! {len(harga)} baris disimpan di '{file_harga}'.")


# ---------- Menu dashboard ----------
def tampilkan_dashboard(peran="staf"):
    tampilkan_ringkasan()
    tampilkan_status_produk()

    while True:
        print("\n==== MENU DASHBOARD ====")
        print("1. Ringkasan Usaha")
        print("2. Status Stok, Harga & Margin Produk")
        print("3. Grafik Tren Penjualan")
        print("4. Grafik Hasil Prediksi")
        print("5. Ekspor Laporan (CSV, bisa dibuka di Excel) - khusus pemilik")
        print("0. Kembali")
        pilihan = input("Masukkan pilihanmu : ").strip()

        if pilihan == "1":
            tampilkan_ringkasan()
        elif pilihan == "2":
            tampilkan_status_produk()
        elif pilihan == "3":
            tampilkan_grafik_penjualan()
        elif pilihan == "4":
            tampilkan_grafik_prediksi()
        elif pilihan == "5":
            # NF-10: staf tidak boleh mengekspor laporan (F-44)
            if not akses_ditolak(peran, "Ekspor Laporan"):
                ekspor_laporan()
        elif pilihan == "0":
            clear()
            break
        else:
            print("Pilihan tidak valid!")


if __name__ == "__main__":
    tampilkan_dashboard()
