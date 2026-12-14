import time
import crud_produk
import stok
import penjualan
import management_event
import riwayat
import prediksi_restock
import prediksi_harga
import auth
from utils import clear
from reset_database import reset_database
from dashboard import tampilkan_dashboard
from database import init_db


def tampilkanMenu(sesi):
    """Menu utama setelah login. Mengembalikan kontrol ke main() saat logout."""
    id_pengguna = sesi["id_pengguna"]
    terakhir_aktif = time.time()      # kapan terakhir kali pengguna memilih menu
    clear()

    while True:
        # Sesi berakhir kalau tidak ada aktivitas selama 30 menit (NF-12)
        if time.time() - terakhir_aktif > auth.MENIT_SESI * 60:
            print(f"\nSesi berakhir karena {auth.MENIT_SESI} menit tanpa aktivitas. Silakan login lagi.")
            return
        terakhir_aktif = time.time()

        # Ambil ulang data pengguna, supaya perubahan peran langsung berlaku
        sesi = auth.segarkan_sesi(sesi)
        if sesi is None:
            print("\nAkun tidak ditemukan. Silakan login lagi.")
            return
        peran = sesi["peran"]

        print(f"\n==== Menu Restokin ====  ({sesi['username']} - {peran})")
        print("1. Menu Manage Produk")
        print("2. Menu Manajemen Stok")
        print("3. Menu Penjualan")
        print("4. Menu Manage Event")
        print("5. Menu Dashboard")
        print("6. Menu Riwayat")
        print("7. Menu Prediksi Restock")
        print("8. Menu Prediksi Harga (khusus pemilik)")
        if peran == "pemilik":
            print("9. Kelola Pengguna")
            print("10. Reset Database")
        print("0. Logout")
        p = input("Masukkan pilihanmu : ").strip()
        print()

        if p == "0":
            clear()
            return
        elif p == "1":
            crud_produk.main(id_pengguna, peran)
        elif p == "2":
            clear()
            stok.menu_stok(id_pengguna)
        elif p == "3":
            clear()
            penjualan.menu_penjualan(id_pengguna)
        elif p == "4":
            clear()
            management_event.main()
        elif p == "5":
            clear()
            tampilkan_dashboard(peran)
        elif p == "6":
            clear()
            riwayat.main()
        elif p == "7":
            clear()
            prediksi_restock.menu_prediksi_restock(id_pengguna)
        elif p == "8":
            if not auth.akses_ditolak(peran, "Menu Prediksi Harga"):
                clear()
                prediksi_harga.menu_prediksi_harga(id_pengguna)
        elif p == "9":
            auth.menu_pengguna(sesi)          # sudah menolak non-pemilik di dalamnya
        elif p == "10":
            if auth.akses_ditolak(peran, "Reset Database"):
                continue
            clear()
            if reset_database(sesi):
                # Semua akun ikut terhapus, jadi pengguna harus login ulang
                print("\nKarena akun ikut terhapus, silakan buat akun pemilik baru.")
                return
        else:
            print("Pilihan tidak valid!")


def main():
    init_db()
    if not auth.ada_pengguna():
        auth.buat_pemilik_pertama()

    while True:
        sesi = auth.layar_login()
        if sesi is None:
            print("Sampai jumpa!")
            break
        tampilkanMenu(sesi)
        if not auth.ada_pengguna():          # misalnya setelah Reset Database
            auth.buat_pemilik_pertama()
