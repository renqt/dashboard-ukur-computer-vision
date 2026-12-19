"""Pengukuran panjang objek dengan computer vision (Python + OpenCV).

Alur: citra -> skala abu-abu -> Gaussian blur -> ambang Otsu -> kontur
      -> kotak pembatas terkecil -> panjang (piksel) -> panjang (cm).
Penggaris dikenali sebagai kontur dengan rasio panjang/lebar terbesar,
buku sebagai kontur terbesar lainnya.
"""
import sys
import cv2

PANJANG_PENGGARIS_CM = 20.0     # panjang skala penggaris acuan (cm)
LUAS_MINIMAL = 0.01             # abaikan kontur < 1% luas citra


def panjang_piksel(kontur):
    """Sisi terpanjang kotak pembatas terkecil (dalam piksel)."""
    (_, _), (w, h), _ = cv2.minAreaRect(kontur)
    # kontur melewati pusat piksel tepi, sehingga ditambah 1 piksel
    return max(w, h) + 1, min(w, h) + 1


def ukur_otsu(path_citra, path_hasil="hasil_deteksi.png"):
    citra = cv2.imread(path_citra)
    if citra is None:
        raise FileNotFoundError(path_citra)

    # 1) Praproses
    abu = cv2.cvtColor(citra, cv2.COLOR_BGR2GRAY)
    abu = cv2.GaussianBlur(abu, (5, 5), 0)

    # 2) Segmentasi dengan ambang Otsu (objek terang, latar gelap)
    _, biner = cv2.threshold(abu, 0, 255,
                             cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if biner[0, 0] == 255:          # latar terang -> balik polaritas
        biner = cv2.bitwise_not(biner)

    # 3) Deteksi kontur luar
    kontur, _ = cv2.findContours(biner, cv2.RETR_EXTERNAL,
                                 cv2.CHAIN_APPROX_SIMPLE)
    batas = LUAS_MINIMAL * citra.shape[0] * citra.shape[1]
    kontur = [c for c in kontur if cv2.contourArea(c) > batas]
    if len(kontur) < 2:
        raise RuntimeError("Penggaris dan buku tidak terdeteksi.")

    # 4) Penggaris: rasio panjang/lebar terbesar; buku: luas terbesar lain
    ukuran = [panjang_piksel(c) for c in kontur]
    i_peng = max(range(len(kontur)),
                 key=lambda i: ukuran[i][0] / ukuran[i][1])
    i_buku = max((i for i in range(len(kontur)) if i != i_peng),
                 key=lambda i: cv2.contourArea(kontur[i]))
    n_ref, n_buku = ukuran[i_peng][0], ukuran[i_buku][0]

    # 5) Konversi piksel -> cm
    k = PANJANG_PENGGARIS_CM / n_ref    # faktor konversi (cm/piksel)
    panjang_cm = k * n_buku

    # 6) Simpan citra beserta kotak deteksi
    for i, warna in ((i_peng, (0, 200, 0)), (i_buku, (0, 0, 255))):
        kotak = cv2.boxPoints(cv2.minAreaRect(kontur[i])).astype(int)
        cv2.polylines(citra, [kotak], True, warna, 3)
    cv2.imwrite(path_hasil, citra)

    return n_ref, n_buku, k, panjang_cm


# ---------------------------------------------------------------- foto percobaan kelompok (Lampiran A makalah)
import numpy as np                   # noqa: E402
from scipy.signal import find_peaks  # noqa: E402

L_REF_CM = 20.0                      # skala penggaris: 0 sampai 20 cm
KOTAK_BUKU = (2, 150, 975, 1320)     # kotak awal GrabCut (x, y, lebar, tinggi)
PITA_X = (1112, 1124)                # lajur kolom pada goresan skala
UKURAN_FOTO = (1600, 1200)           # (tinggi, lebar) foto percobaan


def panjang_buku(citra):
    """Median tinggi objek pada kolom x = 150, 200, ..., 850 (GrabCut)."""
    mask = np.zeros(citra.shape[:2], np.uint8)
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(cv2.GaussianBlur(citra, (5, 5), 0), mask,
                KOTAK_BUKU, bg, fg, 8, cv2.GC_INIT_WITH_RECT)
    objek = ((mask == 1) | (mask == 3)).astype(np.uint8) * 255
    objek = cv2.morphologyEx(objek, cv2.MORPH_OPEN,
                             np.ones((9, 9), np.uint8))
    tinggi, tepi = [], []
    for x in range(150, 851, 50):
        baris = np.where(objek[:, x] > 0)[0]
        tinggi.append(baris.max() - baris.min() + 1)
        tepi.append((x, int(baris.min()), int(baris.max())))
    return float(np.median(tinggi)), objek, tepi


def panjang_penggaris(citra):
    """Jarak goresan 0 cm ke goresan 20 cm (piksel)."""
    abu = cv2.cvtColor(citra, cv2.COLOR_BGR2GRAY).astype(float)
    profil = abu[:, PITA_X[0]:PITA_X[1]].mean(axis=1)
    dasar = cv2.GaussianBlur(profil.reshape(-1, 1), (1, 0), 0.1,
                             sigmaY=15).ravel()
    puncak, _ = find_peaks(dasar - profil, height=6, distance=12)
    puncak = [int(p) for p in puncak if 200 < p < 1410]
    y_0, y_20 = puncak[0], puncak[-1]   # goresan atas, bawah
    return float(y_20 - y_0), y_0, y_20


def ukur_foto(citra, path_hasil):
    n, objek, tepi = panjang_buku(citra)
    n_ref, y0, y20 = panjang_penggaris(citra)
    if not (500 < n < 1600 and 500 < n_ref < 1600):
        raise RuntimeError("Penggaris dan buku tidak terdeteksi.")
    kontur, _ = cv2.findContours(objek, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(citra, [max(kontur, key=cv2.contourArea)], -1, (0, 200, 255), 4)
    for y in (y0, y20):
        cv2.line(citra, (1085, y), (1170, y), (0, 200, 0), 4)
    cv2.arrowedLine(citra, (1060, y0), (1060, y20), (0, 200, 0), 4, tipLength=0.02)
    cv2.arrowedLine(citra, (1060, y20), (1060, y0), (0, 200, 0), 4, tipLength=0.02)
    x, t, b = tepi[7]   # kolom x = 500
    cv2.line(citra, (x - 60, t), (x + 60, t), (0, 0, 255), 4)
    cv2.line(citra, (x - 60, b), (x + 60, b), (0, 0, 255), 4)
    cv2.arrowedLine(citra, (x, t), (x, b), (0, 0, 255), 4, tipLength=0.02)
    cv2.arrowedLine(citra, (x, b), (x, t), (0, 0, 255), 4, tipLength=0.02)
    cv2.imwrite(path_hasil, citra)
    k = L_REF_CM / n_ref
    return n_ref, n, k, k * n


def ukur(path_citra, path_hasil="hasil_deteksi.png"):
    """Foto percobaan kelompok (1200 x 1600 px): GrabCut + goresan skala.
    Citra lain (mis. citra sintetis): ambang Otsu seperti semula."""
    citra = cv2.imread(path_citra)
    if citra is None:
        raise FileNotFoundError(path_citra)
    if citra.shape[:2] == UKURAN_FOTO:
        return ukur_foto(citra, path_hasil)
    return ukur_otsu(path_citra, path_hasil)


if __name__ == "__main__":
    n_ref, n_buku, k, p = ukur(sys.argv[1])
    print(f"Penggaris        : {n_ref:.0f} piksel")
    print(f"Buku             : {n_buku:.0f} piksel")
    print(f"Faktor konversi  : {k:.6f} cm/piksel")
    print(f"Panjang buku     : {p:.4f} cm")
