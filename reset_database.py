from utils import clear
import sqlite3

DB_NAME = "db_restokin.db"

def tampilkan_data(cursor):
    tabel = [
        "pengguna",
        "produk",
        "event",
        "catatan",
        "mutasi_stok",
        "penjualan",
        "prediksi",
        "prediksi_event",
        "rekomendasi_harga",
        "riwayat_harga"
    ]

    print("\n========== ISI DATABASE ==========")

    for nama_tabel in tabel:
        print(f"\n--- Tabel: {nama_tabel} ---")

        cursor.execute(f"SELECT * FROM {nama_tabel}")
        data = cursor.fetchall()

        if not data:
            print("Tabel kosong.")
            continue

        # Menampilkan nama kolom
        nama_kolom = [kolom[0] for kolom in cursor.description]
        print(" | ".join(nama_kolom))
        print("-" * 80)

        # Menampilkan isi tabel
        for baris in data:
            print(" | ".join(str(nilai) for nilai in baris))

        print(f"Total data: {len(data)}")


def reset_database():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()

    try:
        # Tampilkan seluruh data terlebih dahulu
        tampilkan_data(cursor)

        print("\n========== RESET DATABASE ==========")
        konfirmasi = input(
            "\nApakah kamu yakin ingin menghapus seluruh data? (y/n): "
        )

        if konfirmasi.lower() != "y":
            print("\nPenghapusan data dibatalkan.")
            return

        # Urutan penghapusan berdasarkan relasi Foreign Key
        tabel = [
            "prediksi_event",
            "catatan",
            "mutasi_stok",
            "penjualan",
            "rekomendasi_harga",
            "riwayat_harga",
            "prediksi",
            "event",
            "produk",
            "pengguna"
        ]

        for nama_tabel in tabel:
            cursor.execute(f"DELETE FROM {nama_tabel}")

        # Reset AUTO INCREMENT
        cursor.execute("DELETE FROM sqlite_sequence")

        conn.commit()

        print("\nSeluruh data berhasil dikosongkan.")

    except sqlite3.Error as e:
        conn.rollback()
        print(f"\nTerjadi kesalahan: {e}")

    finally:
        conn.close()


if __name__ == "__main__":
    print("Run this file from the main py")
