
"""Mengisi data contoh untuk menguji fitur Riwayat.
Aman dijalankan berulang kali: tidak akan menggandakan data."""
from database import get_connection, init_db
from auth import hash_password

def seed():
    init_db()
    conn = get_connection()
    cur = conn.cursor()

    # 1. Pengguna default (id_pengguna wajib ada di tabel riwayat & penjualan)
    if cur.execute("SELECT COUNT(*) FROM pengguna").fetchone()[0] == 0:
        cur.execute("INSERT INTO pengguna (username, kata_sandi, peran) VALUES ('owner', ?, 'pemilik')",
                    (hash_password("owner12345"),))   # password: owner12345 (disimpan dalam bentuk hash)
    id_user = cur.execute("SELECT id_pengguna FROM pengguna ORDER BY id_pengguna LIMIT 1").fetchone()[0]

    # 2. Produk contoh (dilewati jika SKU sudah ada)
    produk = [
        ("AQ01", "Aqua 600ml", 20, 2, "Aman", 2000, 3000, 2500, 4000, 1000, 1),
        ("KP01", "Kopi Sachet", 5, 3, "Aman", 8000, 13000, 10000, 15000, 5000, 2),
    ]
    for p in produk:
        if not cur.execute("SELECT 1 FROM produk WHERE sku = ?", (p[0],)).fetchone():
            cur.execute("""INSERT INTO produk (sku, nama_produk, stok, batas_stok_min, status_stok,
                harga_modal, harga_jual, harga_min, harga_maks, margin, lead_time, status_arsip)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,0)""", p)
    id_aq = cur.execute("SELECT id_produk FROM produk WHERE sku='AQ01'").fetchone()[0]
    id_kp = cur.execute("SELECT id_produk FROM produk WHERE sku='KP01'").fetchone()[0]

    # 3. Riwayat (hanya diisi jika masih kosong)
    if cur.execute("SELECT COUNT(*) FROM mutasi_stok").fetchone()[0] == 0:
        cur.executemany("""INSERT INTO mutasi_stok
            (id_pengguna, id_produk, jenis_mutasi, jumlah, selisih, tanggal, alasan)
            VALUES (?,?,?,?,?,?,?)""", [
            (id_user, id_aq, "tambah",  50,  50, "2026-11-01 09:00:00", "Restock dari supplier"),
            (id_user, id_aq, "kurang",  10, -10, "2026-11-05 14:30:00", "Barang rusak"),
            (id_user, id_kp, "tambah",  30,  30, "2026-11-10 10:15:00", "Restock menjelang 11.11"),
            (id_user, id_kp, "koreksi", 25,  -5, "2026-11-20 16:00:00", "Stock opname"),
        ])
    if cur.execute("SELECT COUNT(*) FROM riwayat_harga").fetchone()[0] == 0:
        cur.executemany("""INSERT INTO riwayat_harga
            (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
            VALUES (?,?,?,?,?,?)""", [
            (id_user, id_aq, 3000, 3500, "2026-11-03 08:00:00", "manual"),
            (id_user, id_aq, 3500, 3200, "2026-11-15 08:00:00", "rekomendasi"),
            (id_user, id_kp, 12000, 13000, "2026-11-11 00:05:00", "rekomendasi"),
        ])
    if cur.execute("SELECT COUNT(*) FROM penjualan").fetchone()[0] == 0:
        cur.executemany("""INSERT INTO penjualan
            (id_pengguna, id_produk, tanggal, jumlah, harga_satuan, total)
            VALUES (?,?,?,?,?,?)""", [
            (id_user, id_aq, "2026-11-02 11:00:00", 5, 3000, 15000),
            (id_user, id_aq, "2026-11-12 13:20:00", 8, 3500, 28000),
            (id_user, id_kp, "2026-11-11 00:30:00", 12, 13000, 156000),
            (id_user, id_kp, "2026-11-25 19:45:00", 3, 13000, 39000),
        ])
    conn.commit()
    conn.close()
    print("Data contoh siap dipakai.")

if __name__ == "__main__":
    seed()