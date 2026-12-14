import sqlite3
from datetime import date
from database import get_connection, init_db
from utils import format_tanggal, baca_tanggal


def tampilkan_event():
    conn = get_connection()
    data = conn.execute(
        "SELECT id_event, nama_event, tanggal_mulai, tanggal_selesai, faktor_penyesuaian FROM event ORDER BY tanggal_mulai"
    ).fetchall()
    conn.close()

    print("\n===== DAFTAR EVENT =====")
    if not data:
        print("Belum ada event.")
        return

    for id_ev, nama, mulai, selesai, faktor in data:
        persen = round((faktor - 1) * 100)
        print(f"ID: {id_ev} | {nama} | {format_tanggal(mulai)} s.d. {format_tanggal(selesai)} | Pengaruh: {faktor}x ({persen:+d}%)")


def tambah_event():
    print("\n--- Tambah Event Baru ---")
    nama = input("Nama Event                  : ").strip()
    mulai = baca_tanggal(input("Tanggal Mulai (DD-MM-YYYY)  : "))
    selesai = baca_tanggal(input("Tanggal Selesai (DD-MM-YYYY): "))

    if nama == "":
        print("Error: Nama event tidak boleh kosong!")
        return
    if mulai is None or selesai is None:
        print("Error: Format tanggal harus DD-MM-YYYY, contoh 12-12-2026!")
        return

    try:
        tgl_mulai = date.fromisoformat(mulai)
        tgl_selesai = date.fromisoformat(selesai)
        if tgl_selesai < tgl_mulai:
            print("Error: Tanggal selesai tidak boleh lebih awal dari tanggal mulai!")
            return

        persen = float(input("Perubahan stok (%) [contoh: 20 atau -15] : ").strip())
        faktor = round(1 + (persen / 100), 2)
        if faktor <= 0:
            print("Error: Penurunan stok tidak boleh 100% atau lebih!")
            return
    except ValueError:
        print("Error: Angka perubahan stok tidak valid!")
        return

    conn = get_connection()
    with conn:
        conn.execute("""
            INSERT INTO event (nama_event, tanggal_mulai, tanggal_selesai, faktor_penyesuaian)
            VALUES (?, ?, ?, ?)
        """, (nama, mulai, selesai, faktor))
    conn.close()
    print(f"Event '{nama}' berhasil ditambahkan (Faktor: {faktor}x).")


def ubah_event():
    """F-30: Ubah data event."""
    tampilkan_event()
    try:
        id_event = int(input("\nMasukkan ID Event yang akan diubah : ").strip())
    except ValueError:
        print("Error: ID Event harus berupa angka!")
        return

    conn = get_connection()
    event = conn.execute(
        "SELECT nama_event, tanggal_mulai, tanggal_selesai, faktor_penyesuaian FROM event WHERE id_event = ?",
        (id_event,)
    ).fetchone()
    conn.close()

    if not event:
        print("Event tidak ditemukan.")
        return

    nama_lama, mulai_lama, selesai_lama, faktor_lama = event
    persen_lama = round((faktor_lama - 1) * 100)

    print("\n(Tekan Enter jika tidak ingin mengubah data)")
    nama_baru = input(f"Nama Event [{nama_lama}]           : ").strip() or nama_lama
    in_mulai = input(f"Tanggal Mulai [{format_tanggal(mulai_lama)}]     : ").strip()
    in_selesai = input(f"Tanggal Selesai [{format_tanggal(selesai_lama)}] : ").strip()
    # Kosong = tidak diubah. Kalau diisi, ubah dari DD-MM-YYYY ke format database.
    mulai_baru = baca_tanggal(in_mulai) if in_mulai != "" else mulai_lama
    selesai_baru = baca_tanggal(in_selesai) if in_selesai != "" else selesai_lama
    in_persen = input(f"Perubahan stok % [{persen_lama}%]      : ").strip()

    if mulai_baru is None or selesai_baru is None:
        print("Error: Format tanggal harus DD-MM-YYYY, contoh 12-12-2026!")
        return

    try:
        if date.fromisoformat(selesai_baru) < date.fromisoformat(mulai_baru):
            print("Error: Tanggal selesai tidak valid!")
            return

        if in_persen != "":
            faktor_baru = round(1 + (float(in_persen) / 100), 2)
        else:
            faktor_baru = faktor_lama

        if faktor_baru <= 0:
            print("Error: Faktor tidak boleh <= 0!")
            return
    except ValueError:
        print("Error: Input tanggal atau angka tidak valid!")
        return

    conn = get_connection()
    with conn:
        conn.execute("""
            UPDATE event
            SET nama_event = ?, tanggal_mulai = ?, tanggal_selesai = ?, faktor_penyesuaian = ?
            WHERE id_event = ?
        """, (nama_baru, mulai_baru, selesai_baru, faktor_baru, id_event))
    conn.close()
    print("Data event berhasil diperbarui!")


def hapus_event():
    """F-31: Hapus event dengan konfirmasi."""
    tampilkan_event()
    try:
        id_event = int(input("\nMasukkan ID Event yang akan dihapus : ").strip())
    except ValueError:
        print("Error: ID Event harus berupa angka!")
        return

    conn = get_connection()
    event = conn.execute("SELECT nama_event FROM event WHERE id_event = ?", (id_event,)).fetchone()
    if not event:
        print("Event tidak ditemukan.")
        conn.close()
        return

    konfirmasi = input(f"Yakin hapus event '{event[0]}'? (y/n): ").strip().lower()
    if konfirmasi == "y":
        try:
            with conn:
                conn.execute("DELETE FROM event WHERE id_event = ?", (id_event,))
            print("Event berhasil dihapus.")
        except sqlite3.IntegrityError:
            print("Gagal menghapus: Event sedang dipakai oleh data prediksi.")
    else:
        print("Penghapusan dibatalkan.")
    conn.close()


def cek_event_aktif():
    hari_ini = date.today().isoformat()
    conn = get_connection()
    data = conn.execute("""
        SELECT nama_event, faktor_penyesuaian
        FROM event
        WHERE tanggal_mulai <= ? AND tanggal_selesai >= ?
    """, (hari_ini, hari_ini)).fetchall()
    conn.close()

    print(f"\nEvent aktif hari ini ({format_tanggal(hari_ini)}):")
    if not data:
        print("- Tidak ada event aktif.")
        return

    for nama, faktor in data:
        persen = round((faktor - 1) * 100)
        print(f"- {nama} (Faktor: {faktor}x / {persen:+d}%)")


def main():
    init_db()
    while True:
        print("\n===== MANAJEMEN EVENT =====")
        print("1. Tampilkan Event")
        print("2. Tambah Event (F-29)")
        print("3. Ubah Event (F-30)")
        print("4. Hapus Event (F-31)")
        print("5. Cek Event Aktif Hari Ini")
        print("0. Keluar")

        pilihan = input("Pilih menu (0-5): ").strip()

        if pilihan == "1":
            tampilkan_event()
        elif pilihan == "2":
            tambah_event()
        elif pilihan == "3":
            ubah_event()
        elif pilihan == "4":
            hapus_event()
        elif pilihan == "5":
            cek_event_aktif()
        elif pilihan == "0":
            print("Keluar dari manajemen event.")
            break
        else:
            print("Pilihan tidak valid!")