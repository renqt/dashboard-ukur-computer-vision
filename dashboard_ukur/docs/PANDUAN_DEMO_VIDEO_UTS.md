# Panduan demonstrasi dashboard untuk video UTS

Durasi saran: **8–10 menit** (bebas disesuaikan). Syarat soal: **wajah pembicara terlihat**; video diunggah ke **YouTube** dan **tautannya dilampirkan di makalah (PDF)**.

## 1. Persiapan 15 menit sebelum merekam
- [ ] Jalankan `jalankan_dashboard.bat`, buka `http://127.0.0.1:8050`, pastikan banner hijau dan **34 dari 34** angka cocok.
- [ ] Tekan **Mode presentasi**; zoom browser 110–125% (Ctrl + +). Tutup tab/notifikasi lain; resolusi layar 1920×1080.
- [ ] Siapkan makalah `FISIKA_DASAR_FINAL.docx` terbuka di Subbab 4.2–4.3 untuk dicocokkan.
- [ ] **Ukur manual panjang buku dengan penggaris sekarang** dan catat angkanya (dibutuhkan untuk Tabel 4.7 dan tab Manual). Jangan mengarang angka.
- [ ] Siapkan satu foto buku dan penggaris asli (jika ada) untuk tab Foto.
- [ ] Rekam dengan OBS Studio (atau Zoom/Teams ke file): sumber 1 = layar, sumber 2 = webcam di sudut kanan bawah (wajah jelas, cahaya dari depan). Uji suara 10 detik.
- [ ] Pastikan koneksi internet stabil saat mengunggah ke YouTube; dashboard sendiri berjalan tanpa internet.

## 2. Alur dan naskah singkat
| Menit | Tampilan | Yang dikatakan (intisari) |
|---|---|---|
| 0:00–0:45 | Wajah penuh + judul makalah | Perkenalan nama, kelompok 8, mata kuliah, topik (a): besaran, satuan, dimensi, pengukuran, angka penting, ketidakpastian; studi kasus AI: *computer vision* mengukur panjang buku. |
| 0:45–1:45 | Makalah (Bab I–III, Gambar 3.1) | Masalah: piksel bukan satuan panjang; perlu penggaris acuan: **k = L_ref/n_ref**, **L = k·n**. Pipeline OpenCV: abu-abu, Otsu, kontur, kotak pembatas. |
| 1:45–2:45 | Dashboard, tab **Ringkasan** | Data aktual makalah: 20 cm, 1.178 px, 1.276 px (lencana hijau). k = 0,016978 cm/px; L = 21,6638 cm; dilaporkan **(21,66 ± 0,09) cm**. Tunjukkan lencana **Asumsi** (NST 1 mm, ±0,5 px) dan **Skenario**: "yang kuning belum kami ukur, hanya asumsi." Tunjukkan kartu pencocokan: **34 dari 34** angka sama dengan makalah. |
| 2:45–4:00 | Tab **Ketidakpastian** | Turunan parsial = koefisien sensitivitas (kalkulus). Δ maksimum 0,0895; u_c 0,0329; U 0,066. **Penggaris acuan menyumbang 90%** varians: menaikkan resolusi kamera saja tidak banyak membantu. Uji kelinieran: suku orde dua ≈ 1,6×10⁻⁵ cm. |
| 4:00–5:00 | Tab **Monte Carlo** lalu **Kalkulus vs MC** | 1.000.000 percobaan, histogram, interval 95% = 21,606–21,721. Simpangan baku sama dengan u_c (selisih 0,04%) → hampiran linear sah. Klik **Acak seed**: hasil sedikit berubah, kesimpulan tetap. |
| 5:00–6:15 | Tab **Sensitivitas** + kartu **Mutu** | Bergeser 1 px → ±0,017 cm. Skenario kedalaman: Z = 40 cm, ΔZ = 1 cm → **2,5% = 0,54 cm ≈ 6 × Δ**; galat sistematis dapat melebihi ketidakpastian acak → penggaris harus setinggi permukaan buku. Tegaskan ini **skenario**, bukan hasil percobaan. |
| 6:15–7:15 | Interaksi langsung | Ubah **n** menjadi 1300: banner kuning, lencana "Input pengguna", pencocokan makalah nonaktif; klik **Data makalah** untuk kembali. Ketik **L_ref = −5**: pesan galat merah (validasi). |
| 7:15–8:15 | Tab **Foto** | Klik **Pakai foto percobaan kelompok**: terdeteksi 1.178 dan 1.276 px (foto buku + penggaris 20 cm). Lalu klik **Gunakan sebagai n_ref dan n**. (Citra sintetis tetap tersedia, berlabel "bukan data aktual".) |
| 8:15–9:00 | Tab **Manual** | Terisi bawaan "Pembacaan manual pada foto" 21,2 cm (±0,1): selisih 0,46 cm > batas 0,19 cm → **belum konsisten** (Persamaan 2.9). Jelaskan jujur: ini pembacaan pada foto yang sama, bukan pengukuran fisik independen; kemungkinan sebab: penggaris tidak sejajar kamera (skala bergradien ±7%) dan buku punya ketebalan. |
| 9:00–9:30 | Tab **Ekspor** | Unduh Excel; tunjukkan sheet **Parameter** yang memberi status tiap data (aktual/asumsi/skenario). |
| 9:30–10:00 | Wajah penuh | Kesimpulan: AI mempercepat pengukuran tetapi tidak menghilangkan galat; satuan, angka penting, dan ketidakpastian tetap menentukan kualitas hasil. Keterbatasan: asumsi ketidakpastian, satu citra, galat kedalaman. Terima kasih. |

## 3. Hal yang sebaiknya dikatakan secara jujur
- "Data aktual kami hanya tiga angka: 20 cm, 1.178 px, 1.276 px. Ketidakpastian ±0,5 mm dan ±1 piksel adalah **asumsi** yang kami tetapkan."
- "Citra contoh pada dashboard adalah **sintetis** untuk demonstrasi."
- "Tabel skenario kedalaman dan model kamera adalah **perhitungan hipotetis**."
- "Hasil ukur manual: [sebutkan angka Anda bila sudah diukur / belum diukur]."

## 4. Pertanyaan yang mungkin diajukan dosen
| Pertanyaan | Jawaban singkat |
|---|---|
| Mengapa ±0,09 cm, bukan 0,0895? | Satu angka penting untuk ketidakpastian (JCGM 100:2008); nilai dibulatkan ke desimal yang sama. |
| Apa beda Δ maksimum dan u_c? | Δ menjumlahkan semua galat maksimum searah (konservatif). u_c menggabungkan secara kuadratik untuk masukan saling bebas; U = 2u_c ≈ cakupan 95%. |
| Mengapa Monte Carlo jika sudah ada kalkulus? | Untuk memvalidasi hampiran linear (JCGM 101:2008); hasilnya sama (simpangan baku 0,0329 cm). |
| Apakah ini "AI"? | *Computer vision* klasik (Otsu + kontur), cabang AI tanpa pelatihan model; kalibrasi skala tetap persoalan fisika. |
| Apa sumber galat terbesar? | Dalam asumsi kami: pembacaan penggaris (74%). Secara praktis: perbedaan kedalaman (Tabel 4.5). |
| Mengapa tidak Streamlit? | Dibangun dengan Flask + web murni agar seluruh fitur dapat diuji; perhitungan terpisah di `core.py`. |

## 5. Setelah merekam
1. Unggah ke **YouTube** (judul mis. "UTS Fisika Dasar – Kelompok 8 – Dashboard Pengukuran Computer Vision"; visibilitas *Unlisted* atau sesuai ketentuan dosen); pastikan wajah terlihat di seluruh durasi.
2. Salin tautan, tempelkan pada **Lembar Identitas Kelompok** di makalah (ganti penanda kuning `[ISI DATA: ...]`).
3. Lengkapi penanda lain di makalah (lihat `LAPORAN_AUDIT.md`), hapus semua sorotan kuning, **ekspor ke PDF**, dan periksa bahwa tautan dapat diklik.
