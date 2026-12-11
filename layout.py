<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Masuk ke Restokin</title>

  <style>
    /* =====================================================
       1. WARNA 
       ===================================================== */
    :root {
      --hijau-gelap: #065a52;      /* panel kiri */
      --hijau-tombol: #087f72;     /* tombol Masuk, teks "Selamat datang" */
      --teks-gelap: #14303a;       /* judul dan teks utama */
      --teks-abu: #6b7c85;         /* teks pendukung */
      --garis: #dfe5e8;            /* border input */
      --latar-info: #eef3f5;       /* kotak info akun dikunci */
      --putih: #ffffff;

      /* =====================================================
         2. UKURAN
         ===================================================== */
      --ukuran-logo: ;             /* lebar/tinggi logo */
      --ukuran-nama-brand: ;       /* teks "Restokin" */
      --ukuran-tagline: ;          /* "TOKO KECIL. LANGKAH LEBIH PASTI." */
      --ukuran-headline: ;         /* "Stok lebih terarah..." */
      --ukuran-deskripsi: ;        /* paragraf di panel kiri */
      --ukuran-judul-form: ;       /* "Masuk ke Restokin" */
      --ukuran-teks: ;             /* teks biasa, label, input */
      --ukuran-teks-kecil: ;       /* teks info dan catatan bawah */
      --padding-panel: ;           /* jarak isi panel dari tepi */
      --lebar-form: ;              /* lebar kolom form */
      --tinggi-input: ;            /* tinggi kotak input */
      --tinggi-tombol: ;           /* tinggi tombol Masuk */
      --jarak-antar-elemen: ;      /* jarak vertikal antar elemen form */
      --radius: ;                  /* sudut membulat input/tombol/kotak */
    }

    /* =====================================================
       3. STYLE DASAR
       ===================================================== */
    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: "Inter", "Segoe UI", Arial, sans-serif;
      font-size: var(--ukuran-teks);
      color: var(--teks-gelap);
      background: var(--putih);
    }

    /* Layout dua kolom: kiri (branding) dan kanan (form) */
    .halaman {
      display: flex;
      min-height: 100vh;
    }

    /* =====================================================
       4. PANEL KIRI (branding)
       ===================================================== */
    .panel-kiri {
      flex: 1;
      background: var(--hijau-gelap);
      color: var(--putih);
      padding: var(--padding-panel);
      display: flex;
      flex-direction: column;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .brand img {
      width: var(--ukuran-logo);
      height: var(--ukuran-logo);
    }

    .brand span {
      font-size: var(--ukuran-nama-brand);
      font-weight: 700;
    }

    .tagline {
      margin-top: var(--jarak-antar-elemen);
      font-size: var(--ukuran-tagline);
      color: #9fd8cf;
    }

    .headline {
      margin-top: var(--jarak-antar-elemen);
      font-size: var(--ukuran-headline);
      font-weight: 700;
      line-height: 1.25;
    }

    .deskripsi {
      margin-top: var(--jarak-antar-elemen);
      font-size: var(--ukuran-deskripsi);
      color: #b9e0da;
      line-height: 1.6;
    }

    /* =====================================================
       5. PANEL KANAN (form login)
       ===================================================== */
    .panel-kanan {
      flex: 1;
      background: var(--putih);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: var(--padding-panel);
    }

    .form-login {
      width: 100%;
      max-width: var(--lebar-form);
    }

    .sapaan {
      font-size: var(--ukuran-teks-kecil);
      font-weight: 600;
      color: var(--hijau-tombol);
    }

    .form-login h1 {
      margin-top: 8px;
      font-size: var(--ukuran-judul-form);
      color: var(--teks-gelap);
    }

    .sub {
      margin-top: 8px;
      font-size: var(--ukuran-teks);
      color: var(--teks-abu);
    }

    .kolom {
      margin-top: var(--jarak-antar-elemen);
    }

    .kolom label {
      display: block;
      margin-bottom: 8px;
      font-size: var(--ukuran-teks);
    }

    .kolom input {
      width: 100%;
      height: var(--tinggi-input);
      padding: 0 14px;
      font-size: var(--ukuran-teks);
      color: var(--teks-gelap);
      border: 1px solid var(--garis);
      border-radius: var(--radius);
      background: var(--putih);
    }

    .kolom input:focus {
      outline: 2px solid var(--hijau-tombol);
      outline-offset: 1px;
    }

    .tombol-masuk {
      width: 100%;
      height: var(--tinggi-tombol);
      margin-top: var(--jarak-antar-elemen);
      font-size: var(--ukuran-teks);
      font-weight: 600;
      color: var(--putih);
      background: var(--hijau-tombol);
      border: none;
      border-radius: var(--radius);
      cursor: pointer;
    }

    .tombol-masuk:hover { filter: brightness(0.92); }

    .info-akun {
      margin-top: var(--jarak-antar-elemen);
      padding: 16px;
      background: var(--latar-info);
      border-radius: var(--radius);
    }

    .info-akun strong {
      display: block;
      font-size: var(--ukuran-teks-kecil);
      color: var(--teks-gelap);
    }

    .info-akun p {
      margin-top: 6px;
      font-size: var(--ukuran-teks-kecil);
      color: var(--teks-abu);
      line-height: 1.5;
    }

    .catatan {
      margin-top: var(--jarak-antar-elemen);
      font-size: var(--ukuran-teks-kecil);
      color: var(--teks-abu);
    }

    /* Di layar kecil (HP), panel kiri disembunyikan */
    @media (max-width: 768px) {
      .panel-kiri { display: none; }
    }
  </style>
</head>

<body>
  <div class="halaman">

    <!-- ========== PANEL KIRI ========== -->
    <section class="panel-kiri">
      <div class="brand">
        <!-- Ganti src dengan logo hasil export dari Figma -->
        <img src="assets/logo.svg" alt="Logo Restokin">
        <span>Restokin</span>
      </div>

      <p class="tagline">TOKO KECIL. LANGKAH LEBIH PASTI.</p>

      <h2 class="headline">
        Stok lebih terarah.<br>
        Keputusan tetap<br>
        di tangan Anda.
      </h2>

      <p class="deskripsi">
        Catat penjualan, antisipasi restock, dan tinjau saran harga
        tanpa harus paham statistik.
      </p>
    </section>

    <!-- ========== PANEL KANAN ========== -->
    <section class="panel-kanan">
      <!-- Nanti action diarahkan ke logika login backend kalian -->
      <form class="form-login" method="post" action="">
        <p class="sapaan">SELAMAT DATANG</p>
        <h1>Masuk ke Restokin</h1>
        <p class="sub">Gunakan akun dari pemilik toko untuk melanjutkan.</p>

        <div class="kolom">
          <label for="nama-pengguna">nama pengguna</label>
          <input type="text" id="nama-pengguna" name="nama_pengguna"
                 autocomplete="username" required>
        </div>

        <div class="kolom">
          <label for="kata-sandi">kata sandi</label>
          <input type="password" id="kata-sandi" name="kata_sandi"
                 autocomplete="current-password" required>
        </div>

        <button type="submit" class="tombol-masuk">Masuk</button>

        <div class="info-akun">
          <strong>Akun dikunci setelah 5 kali salah</strong>
          <p>Tunggu 15 menit sebelum mencoba lagi. Sesi berakhir setelah
             30 menit tanpa aktivitas.</p>
        </div>

        <p class="catatan">
          Akses mengikuti peran: Pemilik toko atau Staf operasional.
        </p>
      </form>
    </section>

  </div>
</body>
</html>
