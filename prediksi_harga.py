from contextlib import closing
from datetime import datetime
from database import get_connection, init_db
from crud_produk import lihat_produk
from utils import format_rupiah

try:
    from riwayat import riwayat_harga
except ImportError:
    riwayat_harga = None


def hitung_margin_persen(harga_jual, harga_modal):
    if not harga_jual or harga_jual <= 0 or harga_modal is None:
        return 0.0
    return ((harga_jual - harga_modal) / harga_jual) * 100


def atur_batas_harga():
    """Menu untuk mengatur batas harga minimum dan maksimum produk beserta validasinya."""
    print("\n=== ATUR BATAS HARGA PRODUK (MIN & MAKS) ===")
    sku = input("Masukkan kode SKU produk : ").strip().upper()

    with closing(get_connection()) as conn:
        produk = conn.execute("""
            SELECT id_produk, nama_produk, harga_modal, harga_jual, harga_min, harga_maks
            FROM produk WHERE sku = ? AND status_arsip = 0
        """, (sku,)).fetchone()

    if not produk:
        print(f"Produk dengan SKU '{sku}' tidak ditemukan.")
        return

    id_produk, nama_produk, harga_modal, harga_jual, harga_min, harga_maks = produk
    modal_aman = harga_modal if harga_modal is not None else 0

    print(f"\nProduk          : {nama_produk} ({sku})")
    print(f"Harga Modal     : {format_rupiah(modal_aman)}")
    print(f"Harga Jual Kini : {format_rupiah(harga_jual)}")
    print(f"Batas Min Kini  : {format_rupiah(harga_min) if harga_min is not None else 'Belum diatur'}")
    print(f"Batas Maks Kini : {format_rupiah(harga_maks) if harga_maks is not None else 'Belum diatur'}")

    try:
        input_min = input("\nMasukkan Batas Harga Minimum baru (Rp) : ").strip()
        input_maks = input("Masukkan Batas Harga Maksimum baru (Rp): ").strip()

        if not input_min or not input_maks:
            print("Input tidak boleh kosong.")
            return

        baru_min = float(input_min)
        baru_maks = float(input_maks)
    except ValueError:
        print("Gagal: Batas harga harus berupa angka.")
        return

    if baru_min <= 0 or baru_maks <= 0:
        print("Gagal: Batas harga harus lebih besar dari Rp 0.")
        return
    if baru_min < modal_aman:
        print(f"Gagal: Batas harga minimum ({format_rupiah(baru_min)}) tidak boleh di bawah harga modal ({format_rupiah(modal_aman)}).")
        return
    if baru_maks < baru_min:
        print(f"Gagal: Batas harga maksimum ({format_rupiah(baru_maks)}) tidak boleh lebih kecil dari minimum ({format_rupiah(baru_min)}).")
        return
    if harga_jual < baru_min or harga_jual > baru_maks:
        print(f"Peringatan: Harga jual saat ini ({format_rupiah(harga_jual)}) berada di luar rentang batas baru.")

    with closing(get_connection()) as conn, conn:
        conn.execute("""
            UPDATE produk SET harga_min = ?, harga_maks = ?
            WHERE id_produk = ?
        """, (baru_min, baru_maks, id_produk))

    print(f"Berhasil! Batas harga '{nama_produk}' diperbarui ({format_rupiah(baru_min)} - {format_rupiah(baru_maks)}).")


def prediksi_harga(id_pengguna=1):
    print("\n=== PREDIKSI & REKOMENDASI HARGA PRODUK ===")
    sku = input("Masukkan kode SKU produk : ").strip().upper()

    with closing(get_connection()) as conn:
        produk = conn.execute("""
            SELECT id_produk, nama_produk, stok, batas_stok_min,
                    harga_modal, harga_jual, harga_min, harga_maks
            FROM produk WHERE sku = ? AND status_arsip = 0
        """, (sku,)).fetchone()

        if not produk:
            print(f"Produk dengan SKU '{sku}' tidak ditemukan.")
            return

        (id_produk, nama_produk, stok, batas_stok_min,
        harga_modal, harga_jual, harga_min, harga_maks) = produk

        modal_aman = harga_modal if harga_modal is not None else 0

        # 1. Cek apakah rekomendasi untuk produk ini sudah DITOLAK pada periode (bulan) yang sama
        periode_ini = datetime.now().strftime("%Y-%m")
        sudah_ditolak = conn.execute("""
            SELECT tanggal FROM rekomendasi_harga
            WHERE id_produk = ? AND status = 'Ditolak' AND strftime('%Y-%m', tanggal) = ?
            ORDER BY tanggal DESC LIMIT 1
        """, (id_produk, periode_ini)).fetchone()

        if sudah_ditolak:
            print(f"\nInfo: Rekomendasi harga untuk '{nama_produk}' sudah ditolak pada periode ini ({periode_ini}).")
            print("Saran tidak akan muncul lagi hingga periode berikutnya.")
            return

        # 2. Ambil nilai_prediksi terbaru dari tabel prediksi
        row_prediksi = conn.execute("""
            SELECT nilai_prediksi FROM prediksi
            WHERE id_produk = ? AND nilai_prediksi IS NOT NULL
            ORDER BY tanggal_dijalankan DESC, id_prediksi DESC LIMIT 1
        """, (id_produk,)).fetchone()

        terjual_30_hari = conn.execute("""
            SELECT COALESCE(SUM(jumlah), 0) FROM penjualan
            WHERE id_produk = ? AND date(tanggal) >= date('now', '-30 days')
        """, (id_produk,)).fetchone()[0]

        terjual_periode_lalu = conn.execute("""
            SELECT COALESCE(SUM(jumlah), 0) FROM penjualan
            WHERE id_produk = ?
                AND date(tanggal) >= date('now', '-60 days')
                AND date(tanggal) < date('now', '-30 days')
        """, (id_produk,)).fetchone()[0]

        # 3. Cek event aktif hari ini untuk penyesuaian prediksi (F-32)
        hari_ini = datetime.now().strftime("%Y-%m-%d")
        event_aktif = conn.execute("""
            SELECT nama_event, faktor_penyesuaian
            FROM event
            WHERE tanggal_mulai <= ? AND tanggal_selesai >= ?
        """, (hari_ini, hari_ini)).fetchall()

    if row_prediksi and row_prediksi[0] is not None:
        prediksi_dasar = row_prediksi[0]
        sumber_prediksi = "Tabel Prediksi"
    else:
        prediksi_dasar = terjual_30_hari
        sumber_prediksi = "Estimasi Historis 30 Hari"

    faktor_event = 1.0
    nama_event = "Tidak ada"
    if event_aktif:
        nama_event = event_aktif[0][0]
        faktor_event = event_aktif[0][1]

    prediksi_permintaan = round(prediksi_dasar * faktor_event)

    # 4. Aturan penyesuaian harga berbasis prediksi & kondisi stok
    if stok <= batas_stok_min and prediksi_permintaan > 0 and (prediksi_permintaan >= stok or terjual_30_hari >= terjual_periode_lalu):
        persentase = 5.0
        keterangan = "Stok menipis & prediksi permintaan tinggi (Naik 5%)"
    elif stok > (batas_stok_min * 2) and (prediksi_permintaan < (stok * 0.5) or terjual_30_hari < terjual_periode_lalu):
        persentase = -5.0
        keterangan = "Permintaan melambat & stok melimpah (Turun 5%)"
    else:
        persentase = 0.0
        keterangan = "Stok dan prediksi permintaan seimbang (Harga tetap)"

    harga_saran = round(harga_jual + (harga_jual * persentase / 100))

    catatan_batas = ""
    if harga_min is not None and harga_saran < harga_min:
        harga_saran = harga_min
        catatan_batas = " (disesuaikan ke batas minimum)"
    if harga_maks is not None and harga_saran > harga_maks:
        harga_saran = harga_maks
        catatan_batas = " (disesuaikan ke batas maksimum)"

    margin_lama_rp = harga_jual - modal_aman
    margin_lama_persen = hitung_margin_persen(harga_jual, modal_aman)
    margin_baru_rp = harga_saran - modal_aman
    margin_baru_persen = hitung_margin_persen(harga_saran, modal_aman)

    print("\n--- Hasil Analisis & Prediksi Harga ---")
    print(f"Nama Produk          : {nama_produk}")
    print(f"Stok / Batas Min     : {stok} / {batas_stok_min} unit")
    print(f"Terjual 30 Hr Lalu   : {terjual_30_hari} unit")
    print(f"Event Aktif          : {nama_event} ({faktor_event}x)")
    print(f"Prediksi Permintaan  : {prediksi_permintaan} unit ({sumber_prediksi})")
    print(f"Harga Modal          : {format_rupiah(modal_aman)}")
    print(f"Harga Jual Saat Ini  : {format_rupiah(harga_jual)} (Margin: {format_rupiah(margin_lama_rp)} / {margin_lama_persen:.1f}%)")
    print(f"Analisis Kondisi     : {keterangan}")
    print(f"Harga Saran Baru     : {format_rupiah(harga_saran)}{catatan_batas}")
    print(f"Proyeksi Margin Baru : {format_rupiah(margin_baru_rp)} ({margin_baru_persen:.1f}%)")

    # 5. Jika saran adalah HARGA TETAP, jangan catat sebagai 'Diterapkan'
    if persentase == 0.0 or harga_saran == harga_jual:
        print("\nKesimpulan: Tidak diperlukan perubahan harga saat ini.")
        return

    konfirmasi = input("\nTerapkan harga baru ini? (y/n): ").strip().lower()
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with closing(get_connection()) as conn, conn:
        if konfirmasi == "y":
            conn.execute("""
                UPDATE produk SET harga_jual = ?, margin = ?
                WHERE id_produk = ?
            """, (harga_saran, margin_baru_rp, id_produk))

            conn.execute("""
                INSERT INTO rekomendasi_harga (id_produk, harga_saran, persentase, tanggal, status)
                VALUES (?, ?, ?, ?, 'Diterapkan')
            """, (id_produk, harga_saran, persentase, waktu))

            conn.execute("""
                INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
                VALUES (?, ?, ?, ?, ?, 'rekomendasi')
            """, (id_pengguna, id_produk, harga_jual, harga_saran, waktu))

            print("Berhasil! Harga jual produk diperbarui dan tercatat di riwayat harga.")
        else:
            conn.execute("""
                INSERT INTO rekomendasi_harga (id_produk, harga_saran, persentase, tanggal, status)
                VALUES (?, ?, ?, ?, 'Ditolak')
            """, (id_produk, harga_saran, persentase, waktu))

            print(f"Rekomendasi ditolak. Produk ini tidak akan disarankan ulang pada periode {periode_ini}.")


def menu_prediksi_harga(id_pengguna=1):
    init_db()
    while True:
        print("\n=== PRODUK DALAM TABEL SAAT INI ===")
        lihat_produk()
        print("\n=== MENU PREDIKSI & REKOMENDASI HARGA ===")
        print("1. Cek Rekomendasi Harga")
        print("2. Atur Batas Harga (Minimum & Maksimum)")
        print("3. Lihat Riwayat Perubahan Harga")
        print("0. Keluar")
        menu = input("Masukkan pilihan menu dengan angka : ").strip()

        if menu == "1":
            while True:
                prediksi_harga(id_pengguna)
                ulang = input("\nCek produk lain? (y/n): ").strip().lower()
                if ulang != "y":
                    break
        elif menu == "2":
            atur_batas_harga()
        elif menu == "3":
            if riwayat_harga is not None:
                riwayat_harga()
            else:
                print("\nInfo: Modul riwayat.py belum digabung ke branch ini.")
        elif menu == "0":
            print("Keluar dari menu prediksi harga.")
            break
        else:
            print("Masukan tidak valid.")