<div align="center">

# 📦 RESTOKIN

**Aplikasi pendukung keputusan restock & harga dinamis untuk penjual online**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Antarmuka](https://img.shields.io/badge/Antarmuka-CLI-4EAA25)
![Library](https://img.shields.io/badge/Library_eksternal-tidak_ada-success)

*Tugas mata kuliah **Dasar Pemrograman** — Program Studi RPL, Universitas Pendidikan Indonesia Kampus Cibiru*

</div>

---

## ✨ Tentang Restokin

Restokin membantu pemilik online shop menjawab dua pertanyaan yang sering bikin pusing:

1. **Kapan dan berapa banyak** barang harus di-*restock*?
2. **Berapa harga jual** yang sebaiknya dipasang?

Restokin mengolah data produk dan riwayat penjualan menjadi prediksi permintaan,
rekomendasi restock, dan rekomendasi penyesuaian harga. Semua perhitungan memakai
rumus sederhana yang dijalankan langsung di komputer (tanpa internet, tanpa API key).

## 🧩 Fitur

| Modul | Yang bisa dilakukan |
|---|---|
| 📦 **Produk** | Tambah, ubah, cari, lihat, arsipkan/pulihkan produk, dan kelola catatan produk |
| 🏬 **Stok** | Stok masuk, stok keluar (rusak/hilang), koreksi stok opname, riwayat mutasi stok |
| 🧾 **Penjualan** | Catat transaksi (banyak item sekaligus), ringkasan hari ini, riwayat penjualan |
| 🎉 **Event** | Daftarkan event lonjakan (11.11, 12.12, dll.) beserta faktor permintaannya |
| 🔮 **Prediksi Restock** | *Moving Average* & *Exponential Smoothing*, akurasi MAPE, titik pemesanan (ROP), tanggal & jumlah restock |
| 💰 **Prediksi Harga** | Saran naik/turun harga dari level stok & kecepatan jual, batas harga min/maks, terima/tolak saran |
| 📊 **Dashboard** | Ringkasan usaha, status stok (Aman/Waspada/Kritis), grafik tren & prediksi, ekspor laporan CSV |
| 🕘 **Riwayat** | Riwayat stok, harga, dan penjualan dengan filter produk & tanggal |
| 🔐 **Akun** | Login, kunci akun otomatis, sesi 30 menit, peran **pemilik** dan **staf** |

## 👥 Hak Akses

| Fitur | Pemilik | Staf |
|---|:---:|:---:|
| Lihat produk, stok, penjualan, dashboard, riwayat, prediksi restock | ✅ | ✅ |
| Catat penjualan & mutasi stok | ✅ | ✅ |
| Arsip / pulihkan produk | ✅ | ❌ |
| Ubah harga & batas harga, prediksi/rekomendasi harga | ✅ | ❌ |
| Ekspor laporan | ✅ | ❌ |
| Kelola pengguna (tambah pengguna, ubah peran) | ✅ | ❌ |
| Reset database | ✅ | ❌ |

## 🚀 Cara Menjalankan

**Kebutuhan:** hanya **Python 3.10 atau lebih baru**. Tidak ada library yang perlu di-install
(semua memakai bawaan Python: `sqlite3`, `hashlib`, `datetime`, `csv`, `getpass`).

```bash
# 1. Masuk ke folder project
cd Project-DASPRO-main

# 2. Jalankan program
python main.py
```

Pada Windows, kalau `python` tidak dikenali, coba `py main.py`.

### Akun contoh

Database `db_restokin.db` sudah berisi data contoh (produk, penjualan, event, dan prediksi).

| Username | Password | Peran |
|---|---|---|
| `admin` | `admin123` | Pemilik |
| `staf1` | `staf12345` | Staf |

> ⚠️ Ganti password akun contoh kalau aplikasi dipakai sungguhan.
> Kalau database dikosongkan (menu **Reset Database**), Restokin akan meminta
> kamu membuat akun pemilik yang baru.

## 🗂️ Struktur Project

```
Project-DASPRO-main/
├── main.py                # titik awal program
├── menu.py                # menu utama, login, dan sesi
├── auth.py                # akun, hash password, hak akses
├── database.py            # koneksi & pembuatan tabel SQLite
├── crud_produk.py         # manajemen produk & catatan
├── stok.py                # mutasi stok
├── penjualan.py           # pencatatan penjualan
├── management_event.py    # event lonjakan permintaan
├── prediksi_restock.py    # forecasting & rekomendasi restock
├── prediksi_harga.py      # rekomendasi penyesuaian harga
├── dashboard.py           # ringkasan, grafik, ekspor CSV
├── riwayat.py             # riwayat stok, harga, penjualan
├── reset_database.py      # mengosongkan database
├── utils.py               # fungsi bantu (rupiah, tanggal, clear)
├── seed_dummy.py          # data contoh tambahan (opsional)
└── db_restokin.db         # database SQLite beserta data contoh
```

## 🧮 Cara Hitung Singkat

- **Prediksi permintaan** — dari penjualan 3 periode terakhir (mingguan/bulanan) dengan
  *Moving Average* (rata-rata 2 periode terakhir) atau *Exponential Smoothing* (α = 0,3).
  Metode dengan **MAPE** (rata-rata kesalahan persen) lebih kecil disarankan.
- **Titik pemesanan (ROP)** = permintaan harian × lead time + batas stok minimum.
- **Jumlah restock** = target stok − stok saat ini.
- **Event aktif** mengalikan prediksi dengan faktor penyesuaiannya.
- **Saran harga** — naik 5% kalau stok menipis dan penjualan cepat, turun 5% kalau stok
  menumpuk dan penjualan lambat. Hasilnya selalu dijaga di antara harga min dan maks.

## 📝 Catatan

- Tanggal ditampilkan dan diketik dengan format **DD-MM-YYYY**, uang dalam **Rupiah**.
- Prediksi hanya bisa dibuat kalau produk punya data penjualan di **3 periode** terakhir.
- Password disimpan dalam bentuk **hash** (PBKDF2), bukan teks biasa.
- Akun dikunci **15 menit** setelah **5 kali** salah password; sesi berakhir setelah
  **30 menit** tidak ada aktivitas.
- Laporan hasil ekspor (`laporan_*.csv`) tersimpan di folder yang sama dengan `main.py`.

## 🧑‍💻 Tim Pengembang

| Nama | NIM |
|---|---|
| Astrid Aisyah Rahmi | 2607198 |
| Rafa Al-Ghifari | 2613888 |
| Rafly Wijaya | 2605317 |
| Sendi Wiguna | 2601030 |

Dokumen kebutuhan lengkap ada di **SKPL Restokin** (Spesifikasi Kebutuhan Perangkat Lunak).
