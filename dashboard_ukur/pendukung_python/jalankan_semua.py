"""Menjalankan seluruh rangkaian skrip pendukung makalah (urutan sama dengan yang dipakai penyusun).

Hasil: folder img/ berisi citra sintetis, hasil deteksi, dan semua gambar makalah.
Kebutuhan: Python 3, numpy, opencv-python, matplotlib.
Penggunaan:  python jalankan_semua.py
"""
import os, subprocess, sys, shutil
os.makedirs("img", exist_ok=True)
def run(*a):
    print(">>", *a); subprocess.run([sys.executable, *a], check=True)
run("buat_citra_sintetis.py")                       # img/sintetis.png (640 px dan 580 px)
import ukur_buku                                     # program pengukuran (Lampiran A)
print(ukur_buku.ukur("img/sintetis.png", "img/hasil.png"))
run("monte_carlo.py")                                # Lampiran B
run("analisis_sensitivitas.py")                      # Tabel 4.4-4.6 dan sampel Monte Carlo untuk gambar
run("buat_gambar_diagram.py")                        # Gambar 2.1, 3.1, 3.2
run("buat_gambar_analisis.py")                       # Gambar 4.1, 4.2, 4.3
print("Selesai. Untuk memeriksa angka pada dokumen: python audit_dokumen.py FISIKA_DASAR_FINAL.docx && python verifikasi_angka.py")
