import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_NAME = BASE_DIR / "db_restokin.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    # Mengaktifkan dukungan Foreign Key pada SQLite (secara default mati)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    schema_sql = """
    -- Tabel pengguna
    CREATE TABLE IF NOT EXISTS pengguna (
        id_pengguna INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        kata_sandi TEXT NOT NULL,
        peran TEXT NOT NULL,
        jumlah_gagal INTEGER DEFAULT 0,
        waktu_kunci TEXT DEFAULT NULL
    );

    -- Tabel produk
    CREATE TABLE IF NOT EXISTS produk (
        id_produk INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT NOT NULL,
        nama_produk TEXT NOT NULL,
        stok INTEGER DEFAULT 0,
        batas_stok_min INTEGER DEFAULT 0,
        status_stok TEXT DEFAULT NULL,
        harga_modal REAL DEFAULT NULL,
        harga_jual REAL DEFAULT NULL,
        harga_min REAL DEFAULT NULL,
        harga_maks REAL DEFAULT NULL,
        margin REAL DEFAULT NULL,
        lead_time INTEGER DEFAULT NULL,
        status_arsip INTEGER DEFAULT 0
    );

    -- Tabel event
    CREATE TABLE IF NOT EXISTS event (
        id_event INTEGER PRIMARY KEY AUTOINCREMENT,
        nama_event TEXT NOT NULL,
        tanggal_mulai TEXT NOT NULL,
        tanggal_selesai TEXT NOT NULL,
        faktor_penyesuaian REAL DEFAULT NULL
    );

    -- Tabel catatan
    CREATE TABLE IF NOT EXISTS catatan (
        id_catatan INTEGER PRIMARY KEY AUTOINCREMENT,
        id_produk INTEGER NOT NULL,
        tanggal_catatan TEXT NOT NULL,
        isi_catatan TEXT NOT NULL,
        FOREIGN KEY (id_produk) REFERENCES produk (id_produk)
    );

    -- Tabel mutasi_stok
    CREATE TABLE IF NOT EXISTS mutasi_stok (
        id_mutasi INTEGER PRIMARY KEY AUTOINCREMENT,
        id_pengguna INTEGER NOT NULL,
        id_produk INTEGER NOT NULL,
        jenis_mutasi TEXT NOT NULL,
        jumlah INTEGER NOT NULL,
        selisih INTEGER DEFAULT NULL,
        tanggal TEXT NOT NULL,
        alasan TEXT DEFAULT NULL,
        FOREIGN KEY (id_pengguna) REFERENCES pengguna (id_pengguna),
        FOREIGN KEY (id_produk) REFERENCES produk (id_produk)
    );

    -- Tabel penjualan
    CREATE TABLE IF NOT EXISTS penjualan (
        id_penjualan INTEGER PRIMARY KEY AUTOINCREMENT,
        id_pengguna INTEGER NOT NULL,
        id_produk INTEGER NOT NULL,
        tanggal TEXT NOT NULL,
        jumlah INTEGER NOT NULL,
        harga_satuan REAL NOT NULL,
        total REAL DEFAULT NULL,
        FOREIGN KEY (id_pengguna) REFERENCES pengguna (id_pengguna),
        FOREIGN KEY (id_produk) REFERENCES produk (id_produk)
    );

    -- Tabel prediksi
    CREATE TABLE IF NOT EXISTS prediksi (
        id_prediksi INTEGER PRIMARY KEY AUTOINCREMENT,
        id_produk INTEGER NOT NULL,
        tanggal_dijalankan TEXT NOT NULL,
        tanggal_periode TEXT NOT NULL,
        periode TEXT DEFAULT NULL,
        metode TEXT DEFAULT NULL,
        nilai_prediksi REAL DEFAULT NULL,
        akurasi_mape REAL DEFAULT NULL,
        tanggal_restock TEXT DEFAULT NULL,
        jumlah_restock INTEGER DEFAULT NULL,
        status_restock TEXT DEFAULT NULL,
        FOREIGN KEY (id_produk) REFERENCES produk (id_produk)
    );

    -- Tabel prediksi_event (Composite Primary Key)
    CREATE TABLE IF NOT EXISTS prediksi_event (
        id_prediksi INTEGER NOT NULL,
        id_event INTEGER NOT NULL,
        PRIMARY KEY (id_prediksi, id_event),
        FOREIGN KEY (id_prediksi) REFERENCES prediksi (id_prediksi),
        FOREIGN KEY (id_event) REFERENCES event (id_event)
    );

    -- Tabel rekomendasi_harga
    CREATE TABLE IF NOT EXISTS rekomendasi_harga (
        id_rekomendasi INTEGER PRIMARY KEY AUTOINCREMENT,
        id_produk INTEGER NOT NULL,
        harga_saran REAL NOT NULL,
        persentase REAL DEFAULT NULL,
        tanggal TEXT NOT NULL,
        status TEXT DEFAULT NULL,
        FOREIGN KEY (id_produk) REFERENCES produk (id_produk)
    );

    -- Tabel riwayat_harga
    CREATE TABLE IF NOT EXISTS riwayat_harga (
        id_riwayat INTEGER PRIMARY KEY AUTOINCREMENT,
        id_pengguna INTEGER NOT NULL,
        id_produk INTEGER NOT NULL,
        harga_lama REAL NOT NULL,
        harga_baru REAL NOT NULL,
        tanggal TEXT NOT NULL,
        sumber TEXT DEFAULT NULL,
        FOREIGN KEY (id_pengguna) REFERENCES pengguna (id_pengguna),
        FOREIGN KEY (id_produk) REFERENCES produk (id_produk)
    );

    -- Indeks untuk optimasi pencarian Foreign Key
    CREATE INDEX IF NOT EXISTS idx_catatan_produk ON catatan(id_produk);
    CREATE INDEX IF NOT EXISTS idx_mutasi_pengguna ON mutasi_stok(id_pengguna);
    CREATE INDEX IF NOT EXISTS idx_mutasi_produk ON mutasi_stok(id_produk);
    CREATE INDEX IF NOT EXISTS idx_penjualan_pengguna ON penjualan(id_pengguna);
    CREATE INDEX IF NOT EXISTS idx_penjualan_produk ON penjualan(id_produk);
    CREATE INDEX IF NOT EXISTS idx_prediksi_produk ON prediksi(id_produk);
    CREATE INDEX IF NOT EXISTS idx_prediksi_event_id ON prediksi_event(id_event);
    CREATE INDEX IF NOT EXISTS idx_rekomendasi_produk ON rekomendasi_harga(id_produk);
    CREATE INDEX IF NOT EXISTS idx_riwayat_pengguna ON riwayat_harga(id_pengguna);
    CREATE INDEX IF NOT EXISTS idx_riwayat_produk ON riwayat_harga(id_produk);
    """

    cursor.executescript(schema_sql)

    cursor.execute("""
        INSERT OR IGNORE INTO pengguna (id_pengguna, username, kata_sandi, peran)
        VALUES (1, 'admin', 'admin123', 'Admin')
    """)

    conn.commit()
    conn.close()
    print(f"Database '{DB_NAME}' dan seluruh tabel berhasil dibuat.")

if __name__ == "__main__":
    init_db()
