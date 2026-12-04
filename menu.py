import os

def clear():
  os.system('cls' if os.name == 'nt' else 'clear')

def tampilkanMenu(judul):

  while True:
    clear()
    print(f"\n==== {judul} ====")
    print("1. Produk")
    print("2. Stok")
    print("3. Harga")
    print("0. Exit")
    p = input("Masukkan pilihanmu : ")
    print()
    if p == "0":
      clear()
      break
    elif p == "1":
      clear()


def main():
  tampilkanMenu("Menu")
