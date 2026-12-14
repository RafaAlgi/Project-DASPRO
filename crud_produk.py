import sqlite3
from datetime import datetime
from database import get_connection, init_db
from utils import clear, format_rupiah
from auth import akses_ditolak


def cek_status_stok(stok, batas_min):
    if stok <= 0:
        return "Habis"
    elif stok <= batas_min:
        return "Menipis"
    elif stok <= batas_min + 5:
        return "Waspada"
    else:
        return "Aman"


def lihat_produk():
    print("\n=== DAFTAR PRODUK AKTIF ===")
    conn = get_connection()
    with conn:
        data = conn.execute("""
            SELECT sku, nama_produk, stok, batas_stok_min, harga_modal, harga_jual, margin
            FROM produk
            WHERE status_arsip = 0
            ORDER BY nama_produk ASC
        """).fetchall()
    conn.close()

    if not data:
        print("Belum ada data produk.")
        return

    for sku, nama, stok, batas_min, modal, jual, margin in data:
        status = cek_status_stok(stok, batas_min or 0)
        nilai_margin = margin if margin is not None else (jual - modal)
        persen_margin = ((nilai_margin / jual) * 100) if jual > 0 else 0
        print(
            f"SKU: {sku} | {nama} | Stok: {stok} ({status}) | "
            f"Jual: {format_rupiah(jual)} | Margin: {format_rupiah(nilai_margin)} ({persen_margin:.1f}%)"
        )


def cari_produk():
    print("\n=== CARI PRODUK (F-05) ===")
    kata_kunci = input("Masukkan SKU atau Nama Produk : ").strip()

    conn = get_connection()
    with conn:
        data = conn.execute("""
            SELECT sku, nama_produk, stok, batas_stok_min, harga_modal, harga_jual, margin
            FROM produk
            WHERE status_arsip = 0
                AND (sku LIKE ? OR nama_produk LIKE ?)
            ORDER BY nama_produk ASC
        """, (f"%{kata_kunci}%", f"%{kata_kunci}%")).fetchall()
    conn.close()

    if not data:
        print("Produk tidak ditemukan.")
        return

    print("\n--- Hasil Pencarian ---")
    for sku, nama, stok, batas_min, modal, jual, margin in data:
        status = cek_status_stok(stok, batas_min or 0)
        nilai_margin = margin if margin is not None else (jual - modal)
        print(f"SKU: {sku} | {nama} | Stok: {stok} ({status}) | Harga: {format_rupiah(jual)} | Margin: {format_rupiah(nilai_margin)}")


def tambah_produk(id_pengguna=1):
    clear()
    print("\n=== TAMBAH PRODUK BARU ===")

    sku = input("SKU Produk          : ").strip().upper()
    nama_produk = input("Nama Produk         : ").strip()

    if sku == "" or nama_produk == "":
        print("Error: SKU dan Nama Produk wajib diisi!")
        return

    conn = get_connection()
    with conn:
        cek_sku = conn.execute("SELECT 1 FROM produk WHERE UPPER(sku) = ?", (sku,)).fetchone()
        cek_nama = conn.execute("SELECT 1 FROM produk WHERE LOWER(nama_produk) = LOWER(?)", (nama_produk,)).fetchone()
    conn.close()

    if cek_sku:
        print(f"Error: SKU '{sku}' sudah terdaftar!")
        return
    if cek_nama:
        print(f"Error: Nama produk '{nama_produk}' sudah terdaftar!")
        return

    try:
        stok = int(input("Stok Awal           : ").strip())
        batas_stok_min = int(input("Batas Stok Minimum  : ").strip())
        lead_time = int(input("Lead Time (1-365 hr): ").strip())

        if stok < 0 or batas_stok_min < 0:
            print("Error: Stok tidak boleh negatif!")
            return
        if lead_time < 1 or lead_time > 365:
            print("Error: Lead time harus antara 1 sampai 365 hari!")
            return

        harga_modal = float(input("Harga Modal (Rp)    : ").strip())
        harga_jual = float(input("Harga Jual (Rp)     : ").strip())
        harga_min = float(input("Harga Minimum (Rp)  : ").strip())
        harga_maks = float(input("Harga Maksimum (Rp) : ").strip())

        if harga_maks < harga_min:
            print("Error: Harga maksimum tidak boleh lebih kecil dari harga minimum!")
            return
    except ValueError:
        print("Error: Input angka tidak valid!")
        return

    if harga_jual < harga_modal:
        print(f"\nPERINGATAN: Harga jual ({format_rupiah(harga_jual)}) lebih kecil dari harga modal ({format_rupiah(harga_modal)})!")
        lanjut = input("Tetap simpan meskipun rugi? (y/n): ").strip().lower()
        if lanjut != "y":
            print("Data batal disimpan.")
            return

    catatan = input("Catatan Produk (Enter jika kosong) : ").strip()
    status_stok = cek_status_stok(stok, batas_stok_min)
    margin = harga_jual - harga_modal

    print("\n--- Ringkasan ---")
    print("SKU         :", sku)
    print("Nama Produk :", nama_produk)
    print("Stok        :", stok, f"({status_stok})")
    print("Lead Time   :", lead_time, "hari")
    print("Harga Modal :", format_rupiah(harga_modal))
    print("Harga Jual  :", format_rupiah(harga_jual))
    print("Margin      :", format_rupiah(margin))

    if input("\nSimpan data ini? (y/n): ").strip().lower() != "y":
        print("Data batal disimpan.")
        return

    conn = get_connection()
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO produk (
                    sku, nama_produk, stok, batas_stok_min, status_stok,
                    harga_modal, harga_jual, harga_min, harga_maks, margin, lead_time, status_arsip
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """, (
                sku, nama_produk, stok, batas_stok_min, status_stok,
                harga_modal, harga_jual, harga_min, harga_maks, margin, lead_time
            ))

            id_produk_baru = cursor.lastrowid
            waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
                VALUES (?, ?, ?, ?, ?, 'manual')
            """, (id_pengguna, id_produk_baru, harga_jual, harga_jual, waktu))

            if catatan != "":
                cursor.execute("""
                    INSERT INTO catatan (id_produk, tanggal_catatan, isi_catatan)
                    VALUES (?, ?, ?)
                """, (id_produk_baru, waktu, catatan))

        print("Berhasil! Produk tersimpan dengan ID:", id_produk_baru)
    except sqlite3.IntegrityError:
        print("Error: Data produk duplikat!")
    finally:
        conn.close()


def arsip_produk(peran="staf"):
    # NF-10: staf tidak boleh mengarsipkan produk (F-03)
    if akses_ditolak(peran, "Arsip / Pulihkan Produk"):
        return
    print("\n=== ARSIP & PULIHKAN PRODUK (F-03) ===")
    print("1. Arsipkan Produk")
    print("2. Lihat & Pulihkan Produk Terarsip")
    pilih = input("Pilih aksi (1/2) : ").strip()

    if pilih == "1":
        lihat_produk()
        sku = input("\nMasukkan SKU produk yang akan diarsipkan : ").strip().upper()
        conn = get_connection()
        with conn:
            produk = conn.execute(
                "SELECT id_produk, nama_produk FROM produk WHERE sku = ? AND status_arsip = 0",
                (sku,)
            ).fetchone()
            if not produk:
                print("Produk aktif tidak ditemukan.")
            else:
                if input(f"Yakin arsipkan '{produk[1]}'? (y/n): ").strip().lower() == "y":
                    conn.execute("UPDATE produk SET status_arsip = 1 WHERE id_produk = ?", (produk[0],))
                    print("Produk berhasil diarsipkan.")
        conn.close()

    elif pilih == "2":
        conn = get_connection()
        with conn:
            arsip = conn.execute("SELECT sku, nama_produk FROM produk WHERE status_arsip = 1").fetchall()
            if not arsip:
                print("Tidak ada produk yang diarsipkan.")
            else:
                print("\n--- Daftar Produk Terarsip ---")
                for s, n in arsip:
                    print(f"SKU: {s} | Nama: {n}")

                sku = input("\nMasukkan SKU untuk dipulihkan (Enter untuk batal): ").strip().upper()
                if sku != "":
                    conn.execute("UPDATE produk SET status_arsip = 0 WHERE sku = ? AND status_arsip = 1", (sku,))
                    print("Produk berhasil dipulihkan ke daftar aktif.")
        conn.close()

    else:
        print("Pilihan tidak valid.")


def edit_produk(id_pengguna=1, peran="staf"):
    print("\n=== UBAH DATA PRODUK ===")
    sku_cari = input("Masukkan kode SKU produk yang akan diubah : ").strip().upper()

    conn = get_connection()
    with conn:
        produk = conn.execute("""
            SELECT id_produk, sku, nama_produk, stok, batas_stok_min,
                    harga_modal, harga_jual, harga_min, harga_maks, lead_time
            FROM produk WHERE sku = ? AND status_arsip = 0
        """, (sku_cari,)).fetchone()
    conn.close()

    if not produk:
        print(f"Produk dengan SKU '{sku_cari}' tidak ditemukan.")
        return

    (id_produk, sku_lama, nama_lama, stok_lama, batas_min_lama,
    modal_lama, jual_lama, min_lama, maks_lama, lead_lama) = produk

    print(f"\nProduk dipilih: {nama_lama} ({sku_lama})")
    print("Pilih bagian yang ingin diubah:")
    print("1. SKU & Nama Produk")
    print("2. Batas Stok Min & Lead Time")
    print("3. Harga Modal, Harga Jual & Batas Harga")
    bagian = input("Pilihan (1/2/3) : ").strip()

    if bagian == "1":
        sku_baru = input(f"SKU baru [{sku_lama}]           : ").strip().upper() or sku_lama
        nama_baru = input(f"Nama Produk baru [{nama_lama}] : ").strip() or nama_lama

        conn = get_connection()
        with conn:
            cek_sku = conn.execute("SELECT 1 FROM produk WHERE UPPER(sku) = ? AND id_produk != ?", (sku_baru, id_produk)).fetchone()
            cek_nama = conn.execute("SELECT 1 FROM produk WHERE LOWER(nama_produk) = LOWER(?) AND id_produk != ?", (nama_baru, id_produk)).fetchone()
            if cek_sku or cek_nama:
                print("Error: SKU atau Nama Produk sudah dipakai produk lain!")
            else:
                conn.execute("UPDATE produk SET sku = ?, nama_produk = ? WHERE id_produk = ?", (sku_baru, nama_baru, id_produk))
                print("Identitas produk berhasil diperbarui!")
        conn.close()

    elif bagian == "2":
        print("Info: Perubahan jumlah stok dilakukan lewat menu Manajemen Stok agar tercatat di riwayat.")
        try:
            in_batas = input(f"Batas Stok Min baru [{batas_min_lama}]: ").strip()
            batas_baru = int(in_batas) if in_batas != "" else batas_min_lama

            in_lead = input(f"Lead Time baru [{lead_lama} hari]    : ").strip()
            lead_baru = int(in_lead) if in_lead != "" else lead_lama

            if batas_baru < 0:
                print("Error: Batas minimum tidak boleh negatif!")
                return
            if lead_baru < 1 or lead_baru > 365:
                print("Error: Lead time harus 1 - 365 hari!")
                return
        except ValueError:
            print("Error: Input harus berupa angka!")
            return

        status_baru = cek_status_stok(stok_lama, batas_baru)
        conn = get_connection()
        with conn:
            conn.execute("""
                UPDATE produk SET batas_stok_min = ?, status_stok = ?, lead_time = ?
                WHERE id_produk = ?
            """, (batas_baru, status_baru, lead_baru, id_produk))
        conn.close()
        print(f"Batas stok & lead time diperbarui! Status stok: {status_baru}")

    elif bagian == "3":
        # NF-10: staf tidak boleh mengatur harga (F-33 s.d. F-37)
        if akses_ditolak(peran, "Ubah Harga & Batas Harga"):
            return
        try:
            in_modal = input(f"Harga Modal [{format_rupiah(modal_lama)}] : ").strip()
            modal_baru = float(in_modal) if in_modal != "" else modal_lama

            in_jual = input(f"Harga Jual [{format_rupiah(jual_lama)}]   : ").strip()
            jual_baru = float(in_jual) if in_jual != "" else jual_lama

            in_min = input(f"Harga Min [{format_rupiah(min_lama)}]     : ").strip()
            min_baru = float(in_min) if in_min != "" else min_lama

            in_maks = input(f"Harga Maks [{format_rupiah(maks_lama)}]   : ").strip()
            maks_baru = float(in_maks) if in_maks != "" else maks_lama
        except ValueError:
            print("Error: Input harus berupa angka!")
            return

        if jual_baru < modal_baru:
            print("PERINGATAN: Harga jual lebih kecil dari harga modal!")
            if input("Tetap simpan? (y/n): ").strip().lower() != "y":
                return

        margin_baru = jual_baru - modal_baru
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = get_connection()
        with conn:
            conn.execute("""
                UPDATE produk
                SET harga_modal = ?, harga_jual = ?, harga_min = ?, harga_maks = ?, margin = ?
                WHERE id_produk = ?
            """, (modal_baru, jual_baru, min_baru, maks_baru, margin_baru, id_produk))

            if jual_baru != jual_lama:
                conn.execute("""
                    INSERT INTO riwayat_harga (id_pengguna, id_produk, harga_lama, harga_baru, tanggal, sumber)
                    VALUES (?, ?, ?, ?, ?, 'manual')
                """, (id_pengguna, id_produk, jual_lama, jual_baru, waktu))
        conn.close()
        print(f"Harga diperbarui! Margin baru: {format_rupiah(margin_baru)}")
    else:
        print("Pilihan tidak valid.")


def kelola_catatan():
    print("\n=== KELOLA CATATAN PRODUK (F-16 s.d. F-18) ===")
    sku = input("Masukkan kode SKU produk : ").strip().upper()

    conn = get_connection()
    with conn:
        produk = conn.execute("SELECT id_produk, nama_produk FROM produk WHERE sku = ? AND status_arsip = 0", (sku,)).fetchone()
        if not produk:
            print("Produk tidak ditemukan.")
        else:
            id_produk, nama_produk = produk
            catatan_list = conn.execute(
                "SELECT id_catatan, tanggal_catatan, isi_catatan FROM catatan WHERE id_produk = ?",
                (id_produk,)
            ).fetchall()

            print(f"\nCatatan untuk {nama_produk}:")
            if not catatan_list:
                print("- Belum ada catatan.")
            for id_c, tgl, isi in catatan_list:
                print(f"[ID: {id_c}] ({tgl}) : {isi}")

            print("\n1. Tambah Catatan")
            print("2. Ubah Catatan")
            print("3. Hapus Catatan")
            aksi = input("Pilih aksi (1/2/3) : ").strip()

            if aksi == "1":
                isi_baru = input("Tulis catatan baru : ").strip()
                if isi_baru != "":
                    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    conn.execute("INSERT INTO catatan (id_produk, tanggal_catatan, isi_catatan) VALUES (?, ?, ?)", (id_produk, waktu, isi_baru))
                    print("Catatan ditambahkan!")

            elif aksi == "2":
                id_c = input("Masukkan ID Catatan yang diubah : ").strip()
                isi_baru = input("Tulis isi catatan baru : ").strip()
                waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn.execute("UPDATE catatan SET isi_catatan = ?, tanggal_catatan = ? WHERE id_catatan = ? AND id_produk = ?", (isi_baru, waktu, id_c, id_produk))
                print("Catatan diperbarui!")

            elif aksi == "3":
                id_c = input("Masukkan ID Catatan yang dihapus : ").strip()
                if input("Yakin hapus catatan ini? (y/n): ").strip().lower() == "y":
                    conn.execute("DELETE FROM catatan WHERE id_catatan = ? AND id_produk = ?", (id_c, id_produk))
                    print("Catatan dihapus!")
    conn.close()


def main(id_pengguna=1, peran="staf"):
    init_db()
    while True:
        print("\n=== MENU MANAJEMEN PRODUK ===")
        print("1. Lihat Daftar Produk")
        print("2. Cari Produk")
        print("3. Tambah Produk")
        print("4. Ubah Produk")
        print("5. Arsip / Pulihkan Produk")
        print("6. Kelola Catatan Produk")
        print("0. Keluar")
        pilihan = input("Masukkan pilihan menu dengan angka : ").strip()

        if pilihan == "1":
            lihat_produk()
        elif pilihan == "2":
            cari_produk()
        elif pilihan == "3":
            tambah_produk(id_pengguna)
        elif pilihan == "4":
            edit_produk(id_pengguna, peran)
        elif pilihan == "5":
            arsip_produk(peran)
        elif pilihan == "6":
            kelola_catatan()
        elif pilihan == "0":
            print("Keluar dari manajemen produk.")
            break
        else:
            print("Masukan tidak valid.")