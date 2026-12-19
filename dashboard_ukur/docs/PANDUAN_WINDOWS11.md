# Panduan menjalankan dashboard di Windows 11

> Langkah ini disusun mengikuti perilaku standar Python dan pip, tetapi **belum diuji langsung di Windows 11** oleh penyusun (pengujian dilakukan di Linux). Bila ada langkah yang gagal, lihat bagian "Masalah umum".

## A. Persiapan (sekali saja)
1. **Pasang Python 3.10 atau lebih baru** dari <https://www.python.org/downloads/windows/>. Pada layar pertama pemasang, **centang "Add python.exe to PATH"**, lalu *Install Now*.
2. Pastikan komputer **terhubung ke internet** (pemakaian pertama mengunduh NumPy, OpenCV, Flask, dan openpyxl ±100 MB).
3. **Ekstrak** `dashboard_ukur.zip` ke folder biasa, misalnya `C:\Users\NamaAnda\Documents\dashboard_ukur` (jangan menjalankan dari dalam zip, dan hindari folder yang dilindungi OneDrive bila sinkronisasi bermasalah).

## B. Menjalankan (cara termudah)
1. Buka folder `dashboard_ukur`, klik dua kali **`jalankan_dashboard.bat`**.
2. Jendela hitam muncul: tahap 1 membuat lingkungan `.venv`, tahap 2 memasang pustaka (beberapa menit pertama kali), tahap 3 menjalankan server.
3. **Browser terbuka otomatis** di `http://127.0.0.1:8050`. Bila tidak, buka alamat itu secara manual di Chrome atau Edge.
4. Untuk berhenti: tutup jendela hitam atau tekan **Ctrl+C**. Pemakaian berikutnya langsung cepat.

## C. Alternatif lewat PowerShell
```powershell
cd C:\Users\NamaAnda\Documents\dashboard_ukur
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```
Bila PowerShell menolak skrip, Anda tidak perlu mengaktifkan venv; perintah di atas memanggil Python venv secara langsung.

## D. Mencoba cepat
1. Halaman terbuka dengan banner hijau "Memuat data studi kasus makalah" dan hasil **21,66 ± 0,09 cm**.
2. Kartu "Pencocokan dengan angka pada makalah" menunjukkan **34 dari 34** angka cocok (setelah simulasi selesai, ±1 detik).
3. Buka tab **Foto → Pakai citra contoh** untuk mencoba deteksi OpenCV, lalu tab **Ekspor** untuk mengunduh Excel.

## E. Masalah umum
| Gejala | Penyebab / solusi |
|---|---|
| `'py' is not recognized` dan `'python' is not recognized` | Python belum terpasang atau PATH belum dicentang. Pasang ulang Python dengan opsi *Add to PATH*, tutup dan buka kembali jendela. |
| Pemasangan pustaka gagal / lama | Periksa internet atau proxy kampus. Coba jaringan lain, lalu jalankan ulang `.bat`. |
| Port 8050 sudah dipakai | Jalankan `.\.venv\Scripts\python.exe app.py --port 8060` lalu buka `http://127.0.0.1:8060`. |
| Windows SmartScreen memperingatkan file `.bat` | Pilih *More info → Run anyway* (berkas ini tidak berbahaya; Anda dapat membukanya dengan Notepad untuk memeriksa). |
| Halaman kosong / tidak memuat | Muat ulang dengan **Ctrl+F5**; pastikan jendela server masih terbuka. |
| Grafik atau huruf terlalu kecil untuk video | Tekan **Mode presentasi** dan perbesar zoom browser (**Ctrl + +**). |
| Ingin memasang ulang bersih | Hapus folder `.venv` lalu jalankan `jalankan_dashboard.bat`. |

## F. Menjalankan pengujian (opsional)
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```
