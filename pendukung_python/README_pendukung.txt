FILE PENDUKUNG PYTHON - FISIKA_DASAR_FINAL.docx
================================================
Kebutuhan: Python 3 dengan numpy, opencv-python (cv2), matplotlib.

ukur_buku.py               Lampiran A. Mengukur panjang penggaris dan buku pada citra (OpenCV) lalu
                           mengonversi piksel ke cm.  Pemakaian: python ukur_buku.py foto.jpg
monte_carlo.py             Lampiran B. Koefisien sensitivitas, ketidakpastian maksimum/gabungan,
                           dan simulasi Monte Carlo 1.000.000 percobaan (bibit acak 20261208).
analisis_sensitivitas.py   Sumber angka Tabel 4.4 (pergeseran piksel), 4.5 (skenario kedalaman),
                           4.6 (faktor konversi model) dan sampel untuk Gambar 4.2.
buat_citra_sintetis.py     Membuat citra sintetis Gambar 3.2 (penggaris 640 px = 20 cm, buku 580 px).
buat_gambar_diagram.py     Gambar 2.1 (model lubang jarum), 3.1 (diagram alir), 3.2 (tiga panel).
buat_gambar_analisis.py    Gambar 4.1 (anggaran ketidakpastian), 4.2 (Monte Carlo), 4.3 (mockup dashboard).
jalankan_semua.py          Menjalankan semua skrip di atas dengan urutan yang benar.
audit_dokumen.py           Mengekstrak teks DOCX, memeriksa rujukan silang (tabel/gambar/persamaan/subbab),
                           kecocokan sitasi dengan daftar pustaka, kalimat berulang, dan pola placeholder.
verifikasi_angka.py        Menghitung ulang 79 nilai pada tabel dan teks, lalu memeriksa keberadaannya di
                           dokumen (jalankan setelah audit_dokumen.py).

CATATAN: Gambar 3.2 dan Gambar 4.3 memakai citra sintetis, bukan foto percobaan asli.
Nilai ketidakpastian masukan (0,05 cm dan 1 piksel) adalah asumsi penyusun; ubah A_L, A_E,
dan nilai maksimum pada monte_carlo.py bila kelompok memiliki nilai hasil pengukuran berulang.

Catatan: buat_gambar_analisis.py dan buat_gambar_diagram.py adalah skrip gambar versi lama makalah
(18 cm / 640 px / 580 px). Gambar makalah revisi dibuat ulang terpisah; angka rujukan sekarang
20 cm / 1.178 px / 1.276 px (lihat monte_carlo.py dan ukur_buku.py).
