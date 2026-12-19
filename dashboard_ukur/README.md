# Dashboard Pengukuran Objek Berbasis Computer Vision

Aplikasi web lokal untuk makalah UTS **Fisika Dasar – Kelompok 8** (`FISIKA_DASAR_FINAL.docx`). Dashboard menghitung panjang buku dari jumlah piksel pada foto dengan penggaris acuan, menghitung ketidakpastiannya dengan kalkulus (diferensial total), memvalidasinya dengan simulasi Monte Carlo, dan membedakan dengan jelas **data aktual, asumsi, dan skenario**.

![Ringkasan](docs/screenshots/01_ringkasan.png)

> **Catatan teknologi.** Permintaan awal menyebut Streamlit. Streamlit dan Plotly **tidak dapat dipasang dan dijalankan** di lingkungan tempat dashboard ini dibangun (tanpa akses internet), padahal pengujian nyata diwajibkan. Karena itu dashboard dibuat dengan **Python + Flask + antarmuka web murni (HTML/CSS/JS, grafik SVG)** yang seluruhnya dapat diuji. Perhitungan dipisah di `core.py` tanpa dependensi tampilan, sehingga memindahkannya ke Streamlit kelak hanya perlu menulis lapisan tampilan.

## Fitur
| Permintaan | Lokasi di dashboard |
|---|---|
| Input parameter pengukuran | Panel kiri (validasi langsung, status tiap parameter) |
| Perhitungan panjang objek | Tab **Ringkasan** (k = L_ref/n_ref, L = k·n, penulisan hasil dengan satu angka penting) |
| Perhitungan ketidakpastian | Tab **Ketidakpastian** (koefisien sensitivitas, Δ maksimum, u_c, U, kontribusi, uji kelinieran) |
| Analisis sensitivitas | Tab **Sensitivitas** (pergeseran piksel, skenario kedalaman, faktor konversi model) |
| Simulasi Monte Carlo | Tab **Monte Carlo** (M, seed, tombol jalankan ulang dan acak seed) |
| Grafik distribusi hasil | Histogram pada tab Monte Carlo; grafik batang, garis, dan interval pada tab lain |
| Perbandingan kalkulus vs Monte Carlo | Tab **Kalkulus vs MC** (tabel selisih, grafik interval, kesimpulan) |
| Pembandingan dengan ukur manual | Tab **Manual** (Persamaan 2.9; kosong = belum ada data) |
| Deteksi dari foto (OpenCV) | Tab **Foto** (memakai `ukur_buku.py` Lampiran A) |
| Pemeriksaan mutu pemotretan | Kartu di tab Ringkasan (modul 6, Tabel 4.8 makalah) |
| Pencocokan dengan makalah | Kartu "Pencocokan dengan angka pada makalah" (34 butir) |
| Ekspor hasil | Tab **Ekspor** (XLSX, CSV, JSON; memuat status tiap parameter) |
| Demonstrasi video | Tombol **Mode presentasi**, tampilan responsif (desktop, tablet, ponsel) |

## Status data: aktual, asumsi, skenario
Setiap parameter diberi lencana berwarna:

| Lencana | Arti | Contoh |
|---|---|---|
| **Data aktual (makalah)** | Hasil pengamatan kelompok yang tercantum di makalah | L_ref = 20 cm, n_ref = 1.178 px, n = 1.276 px |
| **Asumsi (makalah)** | Nilai penyusun yang belum diukur dan menunggu persetujuan kelompok | NST 1 mm, ±0,5 px per tepi |
| **Skenario simulasi** | Perhitungan hipotetis, bukan hasil percobaan | Z, ΔZ, f, p, daftar periksa mutu |
| **Input pengguna** | Nilai yang diubah di dashboard (bukan data makalah) | n diubah menjadi 600 |
| **Hasil deteksi foto / Skenario: citra sintetis** | Nilai piksel dari foto unggahan / dari citra contoh bawaan | tab Foto |
| **Belum diisi** | Data belum tersedia | hasil ukur manual |

Aturan yang dijaga aplikasi: hasil ukur manual **tidak pernah diisi otomatis**; nilai yang diketik pengguna baru berstatus "aktual" bila kotak "hasil pengukuran aktual kelompok" dicentang; butir daftar periksa mutu tidak dianggap terpenuhi sebelum dicentang; citra contoh bawaan selalu ditandai sintetis (bukan data aktual). Bila parameter inti diubah, banner berubah menjadi peringatan dan pencocokan dengan makalah dinonaktifkan.

## Menjalankan
- **Windows 11:** lihat [docs/PANDUAN_WINDOWS11.md](docs/PANDUAN_WINDOWS11.md) (klik dua kali `jalankan_dashboard.bat`).
- **Linux/macOS:**
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  python app.py            # buka http://127.0.0.1:8050
  python app.py --port 8060 --tanpa-browser    # opsi
  ```
- Panduan video UTS: [docs/PANDUAN_DEMO_VIDEO_UTS.md](docs/PANDUAN_DEMO_VIDEO_UTS.md).

## Struktur proyek
```
dashboard_ukur/
├── app.py                  Server Flask + API (memakai ukur_buku.py tanpa diubah)
├── core.py                 Seluruh rumus dan model dari makalah (tanpa dependensi tampilan)
├── ekspor.py               Pembuat berkas XLSX / CSV / JSON
├── static/                 index.html, style.css, app.js (antarmuka, grafik SVG)
├── contoh/citra_sintetis.png   Citra sintetis 640 px / 580 px (penggaris 20 cm); foto_percobaan.jpg = foto kelompok (1.178 / 1.276 px) (dibuat oleh buat_citra_sintetis.py)
├── pendukung_python/       10 file pendukung dari paket makalah (tanpa perubahan)
├── tests/                  test_core.py, test_api.py, test_ui.py
├── docs/                   panduan, hasil pengujian, usulan pembaruan makalah, screenshots/
├── requirements.txt  requirements-dev.txt
└── jalankan_dashboard.bat  uji_semua.bat
```

## Pemetaan makalah → kode
| Makalah | Fungsi di `core.py` |
|---|---|
| Persamaan 3.1–3.2 (k, L) | `analisis()` |
| Persamaan 2.6, 3.4–3.6 (diferensial total, koefisien sensitivitas) | `analisis()` → `anggaran`, `worst` |
| Persamaan 2.7 (kuadratik), u = a/√3 | `analisis()` → `uc`, `U`, `share` |
| Persamaan 2.8 / 3.3 (relatif) | `analisis()` → `rel_komponen`, `rel_total` |
| Uji kelinieran (Subbab 4.2) | `analisis()` → `d2`, `orde2` |
| Subbab 2.6.4 (penulisan hasil) | `laporkan()` |
| Tabel 4.4 / 4.5 / 4.6 | `pergeseran()` / `skenario_kedalaman()` / `model_skala()` |
| Subbab 3.7, Tabel 4.3 (Monte Carlo) | `monte_carlo()`, `perbandingan()` |
| Persamaan 2.9, Tabel 4.7 | `banding_manual()` |
| Tabel 4.8 modul 6 (mutu) | `validasi_mutu()`, `mutu()` |
| Tabel/angka yang dicocokkan | `verifikasi()` (34 butir) |

## Pemakaian ulang 10 file pendukung
| File | Pemakaian |
|---|---|
| `ukur_buku.py` (Lampiran A) | **Diimpor langsung** oleh `app.py` untuk deteksi foto; hanya jumlah piksel yang diambil, k dan L dihitung ulang di `core.py` |
| `monte_carlo.py` (Lampiran B) | **Pembanding pengujian**: `test_sama_dengan_skrip_lampiran_b` menjalankan skrip ini dan memastikan hasil `core.py` identik |
| `analisis_sensitivitas.py` | Sumber angka Tabel 4.4–4.6; logikanya ada di `core.py` dan diuji menghasilkan angka yang sama |
| `buat_citra_sintetis.py` | Pembuat `contoh/citra_sintetis.png` |
| `buat_gambar_diagram.py`, `buat_gambar_analisis.py`, `jalankan_semua.py` | Gambar makalah; tidak dipakai dashboard |
| `audit_dokumen.py`, `verifikasi_angka.py` | Alat audit makalah; tidak dipakai dashboard |

Satu duplikasi yang disengaja: logika Monte Carlo ada di `monte_carlo.py` (skrip Lampiran B yang harus tetap identik dengan makalah dan tidak dapat diimpor) dan di `core.monte_carlo()` (fungsi yang dapat dipanggil). Urutan pembangkitan acaknya sama dan dijaga oleh uji di atas.

## API (untuk pengembangan)
`GET /api/info` · `POST /api/analisis` · `POST /api/montecarlo` · `POST /api/deteksi` (multipart `file` atau `contoh=1`) · `POST /api/ekspor/{xlsx|csv|json}`. Badan JSON: `{params, sumber, manual, mutu}`. Kesalahan validasi → HTTP 400 `{ok:false, errors:{kolom:pesan}}`.

## Pengujian
```bash
python -m unittest tests.test_core tests.test_api       # tanpa browser, < 2 detik
pip install -r requirements-dev.txt && python -m playwright install chromium
SCREENSHOTS=1 python -m unittest tests.test_ui          # uji antarmuka + membuat screenshot
```
Hasil pengujian dan daftar temuan: [docs/HASIL_PENGUJIAN.md](docs/HASIL_PENGUJIAN.md). Lingkungan pengujian: Python 3.12.3, NumPy 2.5.4, OpenCV 5.0.0, Flask 3.1.3, openpyxl 3.1.5, Playwright 1.63.0.

## Batasan yang perlu diketahui
- Diuji di Linux dengan Chromium; **belum diuji di Windows 11** (langkah Windows mengikuti perilaku standar Python/pip).
- Ketidakpastian bersyarat pada asumsi (NST 1 mm, ±0,5 px per tepi) yang menunggu persetujuan kelompok. Hasil ukur manual belum diisi karena belum tersedia.
- Deteksi foto memakai pengolahan citra klasik (Otsu + kontur): penggaris dan buku harus lebih terang daripada alas dan tidak bersentuhan.
- Server hanya mendengarkan `127.0.0.1` (komputer sendiri); tidak dirancang untuk akses internet.
- Untuk menyertakan dashboard di makalah, lihat [docs/USULAN_PEMBARUAN_MAKALAH.md](docs/USULAN_PEMBARUAN_MAKALAH.md) (makalah final tidak diubah).
