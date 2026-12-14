import crud_produk
import management_event
from utils import clear
from reset_database import reset_database
from dashboard import tampilkan_dashboard

def tampilkanMenu(judul):
  tempts = False
  while True:
    if tempts == False:
      clear()
    tempts = True
    print(f"\n==== {judul} ====")
    print("1. Menu manage produk")
    print("2. Menu manage event")
    print("3. Dashboard")
    print("4. Reset database")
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
      tampilkan_dashboard()
    elif p == "4":
      clear()
      reset_database()
    else:
      print("Pilihan tidak valid!")
      while True:
        p = input("Masukkan pilihanmu : ")
        break


def main():
  tampilkanMenu("Menu")

if __name__ == "__main__":
  print("Jalankan file dari main.py!")



