import os

def clear():
  os.system('cls' if os.name == 'nt' else 'clear')

def konfirmasi():
  while True:
    sure = input("Apakah yakin akan perubahan ini (y/n) : ")
    if sure == "y":
      return True
    elif sure.lower().strip() == "n":
      return False
    print("Input tidak valid!")

if __name__ == "__main__":
  if konfirmasi() != True:
    print("Nope")
  else:
    print("Okay")
