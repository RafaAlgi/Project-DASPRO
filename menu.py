import os
import crud_produk
import management_event
import riwayat
from utils import clear
from reset_database import reset_database

def tampilkanMenu(judul):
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
    print("5. Reset database")
    print("0. Exit")
    p = input("Masukkan pilihanmu : ")
    print()
    if p == "0":
      clear()
      break
    elif p == "1":
      crud_produk.main()
      continue
    elif p == "2":
      clear()
      management_event.main()
    elif p == "3":
      clear()
      print("Under Construction!")
    elif p == "4":
      clear()
      riwayat.main()
    elif p == "5":
      clear()
      reset_database()
    else:
      print("Pilihan tidak valid!")
      while True:
        p = input("Masukkan pilihanmu : ")
        break


def main():
  tampilkanMenu("Menu")
