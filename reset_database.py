import sqlite3
from utils import clear
from pathlib import Path
from database import get_connection, init_db
import auth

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
        # Hash password tidak boleh tampil di layar (NF-09)
        sembunyi = {i for i, k in enumerate(nama_kolom) if k == "kata_sandi"}
        for baris in data:
            teks = []
            for i in range(len(baris)):
                if nama_kolom[i] == "kata_sandi":
                    teks.append("********")
                else:
                    teks.append(str(baris[i]))
            print(" | ".join(teks))

        print(f"Total data: {len(data)}")


def reset_database(sesi):
    """Mengosongkan seluruh database. HANYA boleh dijalankan oleh pemilik.
    Peran dicek ulang langsung dari database (bukan dari data sesi lama),
    lalu pemilik diminta mengetik ulang password sebelum data dihapus."""
    terbaru = auth.segarkan_sesi(sesi)
    if terbaru is None or auth.akses_ditolak(terbaru["peran"], "Reset Database"):
        return False
    if not auth.konfirmasi_password(terbaru):
        print("\nPassword tidak cocok. Reset database dibatalkan.")
        return False

    conn = get_connection()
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
            return False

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
        return True

    except sqlite3.Error as e:
        conn.rollback()
        print(f"\nTerjadi kesalahan: {e}")
        return False

    finally:
        conn.close()
        init_db()


if __name__ == "__main__":
    print("Run this file from the main py")
