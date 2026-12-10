from datetime import date
from database import get_connection

def format_rupiah(angka):
    if angka is None:
        return "Rp 0"
    return f"Rp {int(angka):,}".replace(",", ".")

def ambil_ringkasan_dashboard():
    hari_ini = date.today().isoformat()
    bulan_ini = hari_ini[:7]

    with get_connection() as conn:
        cursor = conn.cursor()

        # 1. Total produk aktif & total nilai aset modal
        cursor.execute("""
            SELECT COUNT(*), COALESCE(SUM(stok * harga_modal), 0)
            FROM produk
            WHERE status_arsip = 0
        """)
        total_produk, total_aset = cursor.fetchone()

        # 2. Jumlah & daftar produk yang stoknya menipis (<= batas_stok_min)
        cursor.execute("""
            SELECT sku, nama_produk, stok, batas_stok_min
            FROM produk
            WHERE status_arsip = 0 AND stok <= batas_stok_min
            ORDER BY stok ASC
            LIMIT 5
        """)
        stok_kritis = cursor.fetchall()

        # 3. Omset & jumlah transaksi bulan ini
        cursor.execute("""
            SELECT COUNT(*), COALESCE(SUM(total), 0)
            FROM penjualan
            WHERE tanggal LIKE ?
        """, (f"{bulan_ini}%",))
        trx_bulan_ini, omzet_bulan_ini = cursor.fetchone()

        # 4. Event aktif hari ini
        cursor.execute("""
            SELECT nama_event, faktor_penyesuaian
            FROM event
            WHERE tanggal_mulai <= ? AND tanggal_selesai >= ?
        """, (hari_ini, hari_ini))
        event_aktif = cursor.fetchall()

    return {
        "tanggal": hari_ini,
        "total_produk": total_produk,
        "total_aset": total_aset,
        "stok_kritis": stok_kritis,
        "trx_bulan_ini": trx_bulan_ini,
        "omzet_bulan_ini": omzet_bulan_ini,
        "event_aktif": event_aktif
    }

def tampilkan_dashboard():
    data = ambil_ringkasan_dashboard()
    lebar = 66

    print("┌" + "─" * lebar + "┐")
    print(f"│ {'DASHBOARD RESTOKIN':^64} │")
    print(f"│ {'Tanggal: ' + data['tanggal']:^64} │")
    print("├" + "─" * lebar + "┤")

    # Baris KPI Utama (2 Kolom sejajar)
    kol1 = f"Produk Aktif : {data['total_produk']} SKU"
    kol2 = f"Transaksi Bln Ini : {data['trx_bulan_ini']}x"
    print(f"│ {kol1:<31} │ {kol2:<30} │")

    kol3 = f"Nilai Aset   : {format_rupiah(data['total_aset'])}"
    kol4 = f"Omzet Bln Ini     : {format_rupiah(data['omzet_bulan_ini'])}"
    print(f"│ {kol3:<31} │ {kol4:<30} │")
    print("├" + "─" * lebar + "┤")

    # Bagian Event Aktif
    print(f"│ {'EVENT AKTIF HARI INI':<64} │")
    if not data["event_aktif"]:
        print(f"│ {'- Tidak ada event aktif (demand normal)':<64} │")
    else:
        for nama, faktor in data["event_aktif"]:
            persen = round((faktor - 1) * 100)
            tanda = "+" if persen > 0 else ""
            teks = f"- {nama} ({faktor}x / {tanda}{persen}%)"
            print(f"│ {teks:<64} │")

    print("├" + "─" * lebar + "┤")

    # Bagian Peringatan Stok Kritis
    print(f"│ {'PERINGATAN STOK MENIPIS (TOP 5)':<64} │")
    if not data["stok_kritis"]:
        print(f"│ {'Semua stok produk dalam batas aman.':<64} │")
    else:
        print(f"│ {'SKU':<10} │ {'Nama Produk':<31} │ {'Stok':>6} │ {'Min':>6} │")
        print("│" + "─" * 12 + "┼" + "─" * 33 + "┼" + "─" * 8 + "┼" + "─" * 8 + "│")
        for sku, nama, stok, batas_min in data["stok_kritis"]:
            # Potong nama produk jika terlalu panjang agar tabel tidak bergeser
            nama_pendek = (nama[:28] + "...") if len(nama) > 31 else nama
            print(f"│ {sku:<10} │ {nama_pendek:<31} │ {stok:>6} │ {batas_min:>6} │")

    print("└" + "─" * lebar + "┘\n")

if __name__ == "__main__":
    tampilkan_dashboard()
