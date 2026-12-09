import sqlite3
from datetime import date

DB_NAME = "db_restokin.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def format_faktor_ke_persen(faktor):
    """Mengubah pengali (misal 1.2) menjadi teks yang mudah dibaca: '1.2x (+20%)'."""
    persen = round((faktor - 1) * 100)
    tanda = "+" if persen > 0 else ""
    return f"{faktor}x ({tanda}{persen}%)"

def tambah_event(nama_event, tanggal_mulai, tanggal_selesai, faktor):
    if not nama_event or not nama_event.strip():
        print("Nama event tidak boleh kosong.")
        return

    try:
        mulai = date.fromisoformat(tanggal_mulai)
        selesai = date.fromisoformat(tanggal_selesai)

        if selesai < mulai:
            print("Tanggal selesai tidak valid (lebih awal dari tanggal mulai).")
            return

        if faktor <= 0:
            print("Penurunan stok tidak boleh 100% atau lebih.")
            return

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO event
                (nama_event, tanggal_mulai, tanggal_selesai, faktor_penyesuaian)
                VALUES (?, ?, ?, ?)
            """, (nama_event.strip(), tanggal_mulai, tanggal_selesai, faktor))

        print(f"Event berhasil ditambahkan dengan penyesuaian {format_faktor_ke_persen(faktor)}.")

    except ValueError:
        print("Format tanggal harus YYYY-MM-DD.")
    except sqlite3.Error as e:
        print("Terjadi kesalahan database:", e)

def tampilkan_event():
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM event ORDER BY tanggal_mulai")
            data = cursor.fetchall()

        print("\n===== DAFTAR EVENT =====")
        if not data:
            print("Belum ada event.")
            return

        for event in data:
            info_faktor = format_faktor_ke_persen(event[4])
            print(f"""ID          : {event[0]}
Nama        : {event[1]}
Mulai       : {event[2]}
Selesai     : {event[3]}
Penyesuaian : {info_faktor}
-------------------------""")
    except sqlite3.Error as e:
        print("Gagal mengambil data event:", e)

def hapus_event(id_event):
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM event WHERE id_event = ?", (id_event,))

            if cursor.rowcount == 0:
                print("Event tidak ditemukan.")
            else:
                print("Event berhasil dihapus.")

    except sqlite3.IntegrityError:
        print("Gagal menghapus: Event masih digunakan oleh data prediksi.")
    except sqlite3.Error as e:
        print("Terjadi kesalahan database:", e)

def cek_event_aktif(tanggal=None):
    if tanggal is None:
        tanggal = date.today().isoformat()

    try:
        date.fromisoformat(tanggal)

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT nama_event, faktor_penyesuaian
                FROM event
                WHERE tanggal_mulai <= ?
                AND tanggal_selesai >= ?
            """, (tanggal, tanggal))
            data = cursor.fetchall()

        print(f"\nEvent aktif pada {tanggal}:")
        if not data:
            print("Tidak ada event aktif.")
            return []

        for event in data:
            print(f"- {event[0]} -> Penyesuaian Stok: {format_faktor_ke_persen(event[1])}")

        return data

    except ValueError:
        print("Format tanggal harus YYYY-MM-DD.")
        return []
    except sqlite3.Error as e:
        print("Terjadi kesalahan database:", e)
        return []

# Menu pengujian fungsi
if __name__ == "__main__":
    tampilkan_event()
    cek_event_aktif()

    while True:
        print("\n===== MANAJEMEN EVENT RESTOKIN =====")
        print("1. Tambah Event")
        print("2. Tampilkan Event")
        print("3. Hapus Event")
        print("4. Cek Event Aktif")
        print("5. Keluar")

        pilihan = input("Pilih menu (1-5): ").strip()

        if pilihan == "1":
            nama = input("Nama Event: ")
            mulai = input("Tanggal Mulai (YYYY-MM-DD): ").strip()
            selesai = input("Tanggal Selesai (YYYY-MM-DD): ").strip()
            
            print("\nPerkiraan perubahan kebutuhan stok saat event:")
            print("Contoh: ketik 25 jika stok naik 25%, atau -20 jika stok turun 20%")
            
            try:
                input_persen = input("Perubahan stok (%): ").replace("%", "").replace(",", ".").strip()
                persen = float(input_persen)
                
                # Konversi persen ke faktor pengali (misal: 25% -> 1.25, -20% -> 0.8)
                faktor = round(1 + (persen / 100), 4)
                tambah_event(nama, mulai, selesai, faktor)
            except ValueError:
                print("Input tidak valid! Masukkan angka persentase (contoh: 20 atau -15).")

        elif pilihan == "2":
            tampilkan_event()

        elif pilihan == "3":
            try:
                id_event = int(input("Masukkan ID Event: "))
                hapus_event(id_event)
            except ValueError:
                print("Input tidak valid! ID Event harus berupa angka bulat.")

        elif pilihan == "4":
            tanggal = input("Masukkan tanggal (YYYY-MM-DD, kosongkan untuk hari ini): ").strip()
            cek_event_aktif(tanggal if tanggal else None)

        elif pilihan == "5":
            print("Program selesai.")
            break

        else:
            print("Pilihan tidak valid!")