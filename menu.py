import os
import crud_produk
import stok
import penjualan
import management_event
import riwayat
import prediksi_restock
import prediksi_harga
from utils import clear
from reset_database import reset_database
from dashboard import tampilkan_dashboard
from database import init_db


def tampilkanMenu(judul, id_pengguna=1):
    tempts = False
    while True:
        if tempts == False:
            clear()
        tempts = True
        print(f"\n==== {judul} ====")
        print("1. Menu Manage Produk")
        print("2. Menu Manajemen Stok")
        print("3. Menu Penjualan")
        print("4. Menu Manage Event")
        print("5. Menu Dashboard")
        print("6. Menu Riwayat")
        print("7. Menu Prediksi Restock")
        print("8. Menu Prediksi Harga")
        print("9. Reset Database")
        print("0. Exit")
        p = input("Masukkan pilihanmu : ").strip()
        print()

        if p == "0":
            clear()
            break
        elif p == "1":
            crud_produk.main(id_pengguna)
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
            tampilkan_dashboard()
        elif p == "6":
            clear()
            riwayat.main()
        elif p == "7":
            clear()
            prediksi_restock.menu_prediksi_restock(id_pengguna)
        elif p == "8":
            clear()
            prediksi_harga.menu_prediksi_harga(id_pengguna)
        elif p == "9":
            clear()
            reset_database()
        else:
            print("Pilihan tidak valid!")


def main(id_pengguna=1):
    init_db()
    tampilkanMenu("Menu", id_pengguna)