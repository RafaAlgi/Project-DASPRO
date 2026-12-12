import os
import crud_produk
import management_event
import riwayat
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
    print("1. Menu manage produk")
    print("2. Menu manage event")
    print("3. Menu Dashboard")
    print("4. Menu Riwayat")
    print("5. Menu Prediksi Harga")
    print("6. Reset database")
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
      management_event.main()
    elif p == "3":
      clear()
      tampilkan_dashboard()
    elif p == "4":
      clear()
      riwayat.main()
    elif p == "5":
      clear()
      prediksi_harga.menu_prediksi_harga(id_pengguna)
    elif p == "6":
      clear()
      reset_database()
    else:
      print("Pilihan tidak valid!")

def main(id_pengguna=1):
  init_db()
  tampilkanMenu("Menu", id_pengguna)