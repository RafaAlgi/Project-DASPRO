from datetime import datetime
from database import get_connection, init_db
from utils import clear, format_rupiah, format_tanggal as format_tanggal_saja, baca_tanggal


# ---------- Fungsi bantu: format tampilan ----------
def format_waktu(teks):
    """'2026-11-05 14:30:00' -> '05-11-2026 14:30' (NF-07: dd-mm-yyyy)."""
    try:
        return datetime.strptime(teks[:16], "%Y-%m-%d %H:%M").strftime("%d-%m-%Y %H:%M")
    except (ValueError, TypeError):
        return str(teks)


# ---------- Fungsi bantu: input filter ----------
def input_tanggal(label):
    """Enter = tanpa batas. Mengembalikan 'YYYY-MM-DD' (format database),
    None kalau dikosongkan, atau False kalau format salah."""
    teks = input(f"{label} (DD-MM-YYYY, Enter = semua) : ").strip()
    if teks == "":
        return None
    hasil = baca_tanggal(teks)
    if hasil is None:
        print("Format tanggal harus DD-MM-YYYY, contoh 05-11-2026.")
        return False
    return hasil

def input_filter_umum():
    """Meminta filter produk + rentang tanggal. Mengembalikan (sku, mulai, selesai) atau None jika batal."""
    print("\n--- Filter (kosongkan lalu Enter untuk melewati) ---")
    sku = input("SKU produk                         : ").strip().upper() or None
    if sku:
        conn = get_connection()
        ada = conn.execute("SELECT 1 FROM produk WHERE sku = ?", (sku,)).fetchone()
        conn.close()
        if not ada:
            print(f"Produk dengan SKU '{sku}' tidak ditemukan.")
            return None

    mulai = input_tanggal("Tanggal mulai                      ")
    if mulai is False:
        return None
    selesai = input_tanggal("Tanggal selesai                    ")
    if selesai is False:
        return None
    if mulai and selesai and selesai < mulai:
        print("Tanggal selesai tidak boleh lebih awal dari tanggal mulai.")
        return None
    return sku, mulai, selesai

def bangun_where(kolom_tanggal, sku, mulai, selesai, kolom_ekstra=None, nilai_ekstra=None):
    """Menyusun klausa WHERE dari filter yang diisi saja."""
    kondisi, param = [], []
    if sku:
        kondisi.append("p.sku = ?");                    param.append(sku)
    if mulai:
        kondisi.append(f"date({kolom_tanggal}) >= ?");  param.append(mulai)
    if selesai:
        kondisi.append(f"date({kolom_tanggal}) <= ?");  param.append(selesai)
    if kolom_ekstra and nilai_ekstra:
        kondisi.append(f"{kolom_ekstra} = ?");          param.append(nilai_ekstra)
    where = (" WHERE " + " AND ".join(kondisi)) if kondisi else ""
    return where, param

def ringkas_filter(sku, mulai, selesai, ekstra=None):
    bagian = [f"SKU={sku or 'semua'}",
              f"dari={format_tanggal_saja(mulai) if mulai else '-'}",
              f"sampai={format_tanggal_saja(selesai) if selesai else '-'}"]
    if ekstra:
        bagian.append(ekstra)
    return ", ".join(bagian)


# ---------- Tampilan tabel ----------
def cetak_tabel(judul, header, lebar, baris):
    print(f"\n===== {judul} =====")
    if not baris:
        print("Tidak ada data yang cocok dengan filter.")
        return
    garis = "-" * (sum(lebar) + 3 * len(lebar))
    print(" | ".join(h.ljust(w) for h, w in zip(header, lebar)))
    print(garis)
    for b in baris:
        print(" | ".join(str(v)[:w].ljust(w) for v, w in zip(b, lebar)))
    print(garis)
    print(f"Total: {len(baris)} baris")


# ---------- Tiga jenis riwayat ----------
def riwayat_stok():
    print("\n=== RIWAYAT PERUBAHAN STOK ===")
    f = input_filter_umum()
    if f is None:
        return
    sku, mulai, selesai = f
    jenis = input("Jenis mutasi (tambah/kurang/koreksi, Enter = semua) : ").strip().lower() or None
    if jenis and jenis not in ("tambah", "kurang", "koreksi"):
        print("Jenis mutasi tidak dikenal.")
        return

    where, param = bangun_where("m.tanggal", sku, mulai, selesai, "m.jenis_mutasi", jenis)
    conn = get_connection()
    data = conn.execute(f"""
        SELECT m.tanggal, p.sku, p.nama_produk, m.jenis_mutasi, m.jumlah, m.selisih,
               COALESCE(m.alasan, '-'), COALESCE(u.username, '-')
        FROM mutasi_stok m
        JOIN produk p ON p.id_produk = m.id_produk
        LEFT JOIN pengguna u ON u.id_pengguna = m.id_pengguna
        {where} ORDER BY m.tanggal DESC, m.id_mutasi DESC""", param).fetchall()
    conn.close()

    baris = [(format_waktu(t), s, n, j, jm, (f"{sl:+d}" if sl is not None else "-"), a, u)
             for t, s, n, j, jm, sl, a, u in data]
    print(f"Filter: {ringkas_filter(sku, mulai, selesai, f'jenis={jenis}' if jenis else None)}")
    cetak_tabel("RIWAYAT STOK",
                ["Tanggal", "SKU", "Produk", "Jenis", "Jumlah", "Selisih", "Alasan", "Oleh"],
                [16, 6, 16, 8, 6, 7, 22, 8], baris)

def riwayat_harga():
    print("\n=== RIWAYAT PERUBAHAN HARGA ===")
    f = input_filter_umum()
    if f is None:
        return
    sku, mulai, selesai = f
    sumber = input("Sumber (manual/rekomendasi, Enter = semua)      : ").strip().lower() or None

    where, param = bangun_where("r.tanggal", sku, mulai, selesai, "r.sumber", sumber)
    conn = get_connection()
    data = conn.execute(f"""
        SELECT r.tanggal, p.sku, p.nama_produk, r.harga_lama, r.harga_baru,
               COALESCE(r.sumber, '-'), COALESCE(u.username, '-')
        FROM riwayat_harga r
        JOIN produk p ON p.id_produk = r.id_produk
        LEFT JOIN pengguna u ON u.id_pengguna = r.id_pengguna
        {where} ORDER BY r.tanggal DESC, r.id_riwayat DESC""", param).fetchall()
    conn.close()

    baris = [(format_waktu(t), s, n, format_rupiah(lama), format_rupiah(baru), src, u)
            for t, s, n, lama, baru, src, u in data]
    print(f"Filter: {ringkas_filter(sku, mulai, selesai, f'sumber={sumber}' if sumber else None)}")
    cetak_tabel("RIWAYAT HARGA",
                ["Tanggal", "SKU", "Produk", "Harga Lama", "Harga Baru", "Sumber", "Oleh"],
                [16, 6, 16, 11, 11, 11, 8], baris)

def riwayat_penjualan():
    print("\n=== RIWAYAT PENJUALAN ===")
    f = input_filter_umum()
    if f is None:
        return
    sku, mulai, selesai = f

    where, param = bangun_where("s.tanggal", sku, mulai, selesai)
    conn = get_connection()
    data = conn.execute(f"""
        SELECT s.tanggal, p.sku, p.nama_produk, s.jumlah, s.harga_satuan,
               COALESCE(s.total, s.jumlah * s.harga_satuan), COALESCE(u.username, '-')
        FROM penjualan s
        JOIN produk p ON p.id_produk = s.id_produk
        LEFT JOIN pengguna u ON u.id_pengguna = s.id_pengguna
        {where} ORDER BY s.tanggal DESC, s.id_penjualan DESC""", param).fetchall()
    conn.close()

    baris = [(format_waktu(t), s, n, jm, format_rupiah(h), format_rupiah(tot), u)
            for t, s, n, jm, h, tot, u in data]
    print(f"Filter: {ringkas_filter(sku, mulai, selesai)}")
    cetak_tabel("RIWAYAT PENJUALAN",
                ["Tanggal", "SKU", "Produk", "Jumlah", "Harga Sat.", "Total", "Oleh"],
                [16, 6, 16, 6, 11, 12, 8], baris)
    if data:
        print(f"Total unit terjual : {sum(d[3] for d in data)}")
        print(f"Total pendapatan   : {format_rupiah(sum(d[5] for d in data))}")


# ---------- Submenu ----------
def main():
    init_db()
    clear()
    while True:
        print("\n==== MENU RIWAYAT ====")
        print("1. Riwayat perubahan stok")
        print("2. Riwayat perubahan harga")
        print("3. Riwayat penjualan")
        print("0. Kembali")
        pilihan = input("Masukkan pilihanmu : ").strip()

        if pilihan == "1":
            riwayat_stok()
        elif pilihan == "2":
            riwayat_harga()
        elif pilihan == "3":
            riwayat_penjualan()
        elif pilihan == "0":
            clear()
            break
        else:
            print("Pilihan tidak valid!")