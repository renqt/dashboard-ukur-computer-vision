# Hasil pengujian dashboard

**Lingkungan:** Linux, Chromium (Playwright). Python 3.12.3, NumPy 2.5.4, OpenCV 5.0.0, Flask 3.1.3, openpyxl 3.1.5, Playwright 1.63.0.
**Hasil akhir:** **82 uji, semuanya lolos** (jalankan dari folder paket akhir: `python -m unittest discover -s tests -t .`, ±70 detik).
Dashboard juga dijalankan sebagai server sungguhan dari folder yang namanya mengandung spasi; halaman, `/api/info`, `/api/analisis`, dan `/api/deteksi` merespons benar.

## Cakupan
| Berkas | Jumlah uji | Yang diuji |
|---|---|---|
| `tests/test_core.py` | 43 | Seluruh angka makalah (Tabel 4.1–4.6, Persamaan 3.4–3.6, Monte Carlo Tabel 4.3); identik dengan skrip Lampiran B; penulisan hasil; Persamaan 2.9 termasuk tepat di batas 0,15 cm; **validasi input** (negatif, nol, kosong, NaN/inf, batas atas, bilangan non-bulat, daftar angka, lintas-kolom); status aktual/asumsi/skenario/pengguna; mutu pemotretan; ekspor JSON/CSV/XLSX; deteksi pada citra asli dan citra diperkecil; Monte Carlo cocok dengan kalkulus pada parameter lain |
| `tests/test_api.py` | 18 | Semua endpoint, kode status 200/400/404/405/413/422, badan permintaan rusak, unggah PNG/JPG, berkas bukan citra, citra tanpa objek, berkas > 10 MB, tiga format ekspor |
| `tests/test_ui.py` | 21 | Di browser sungguhan: muat awal, semua tab, navigasi keyboard dan hash, ubah input, tombol Data makalah, **validasi di layar** (8 kolom + lintas-kolom), pemulihan, Monte Carlo (jalankan ulang, acak seed, ubah M), kalkulus vs MC, pembandingan manual (konsisten, tidak, tepat di batas, aktual, kosong), skenario dan dasar pelaporan, deteksi foto (contoh, unggah, 4 jenis galat), **unduh XLSX/CSV/JSON dan isi berkasnya**, ekspor saat input tidak valid, mode presentasi, **tampilan ponsel 390 px dan tablet 820 px tanpa gulir horizontal**, perubahan input cepat, tanpa galat konsol |

## Pencocokan dengan makalah
Kartu "Pencocokan dengan angka pada makalah" membandingkan **34 angka** yang dihitung dashboard dengan angka tercetak di makalah (Tabel 4.1–4.6, Persamaan 3.4–3.6, anggaran ketidakpastian, uji kelinieran, Monte Carlo). Hasil: **34 dari 34 sama**. Tidak ada ketidaksesuaian antara dashboard dan makalah.

## Temuan saat pengujian dan perbaikannya
| # | Temuan | Perbaikan |
|---|---|---|
| 1 | Daftar "0,5; 1; 2" terbaca sebagai 0, 5, 1, 2 (koma desimal dipecah) | Parser daftar ditulis ulang; kini ada petunjuk "Dibaca sebagai: …" di bawah kolom daftar |
| 2 | Jarak Z pada tabel faktor konversi bawaan (30–60 cm) berbeda dari Tabel 4.6 makalah (20, 30, 40, 60 cm) | Dipisah menjadi kolom sendiri (`Zs_list`) berbawaan sama dengan makalah |
| 3 | Pada layar 390 px halaman dapat digeser horizontal (lebar 889 px) | Perbaikan grid dan `min-width`; diuji di 390 px dan 820 px |
| 4 | Badan permintaan non-JSON diam-diam diperlakukan sebagai nilai bawaan | Kini ditolak dengan HTTP 400 |
| 5 | Dashboard belum memuat modul mutu pemotretan yang ada di Tabel 4.8 dan Gambar 4.3 makalah | Ditambahkan (daftar periksa tanpa nilai bawaan "terpenuhi", galat kedalaman, ekspor) |
| 6 | Tampilan: label tab terpotong, seed berformat ribuan, "-0,0000", satuan "± piksel" janggal, label sumbu terpotong, pesan memakai titik desimal | Diperbaiki satu per satu |

## Yang belum atau tidak diuji
- **Windows 11** (peluncur `.bat` dan langkah pemasangan belum dijalankan di Windows).
- Pemasangan dari nol lewat `pip install -r requirements.txt` di lingkungan bersih (lingkungan uji tanpa internet; pustaka sudah terpasang sebelumnya).
- Peramban selain Chromium (Chrome dan Edge berbasis Chromium; Firefox dan Safari tidak diuji).
- Deteksi pada **foto asli kelompok** (belum tersedia); yang diuji adalah citra sintetis, versi diperkecil, dan JPEG.
- Streamlit tidak digunakan (lihat catatan di README).
