"""core.py - perhitungan inti dashboard (satu sumber kebenaran, tanpa dependensi tampilan).

Semua rumus mengikuti makalah FISIKA_DASAR_FINAL.docx:
  Persamaan 2.6  : ketidakpastian maksimum (diferensial total, kasus terburuk)
  Persamaan 2.7  : ketidakpastian standar gabungan (kuadratik)
  Persamaan 2.8/3.3 : ketidakpastian relatif model perkalian-pembagian
  Persamaan 2.9  : kriteria konsistensi |x1 - x2| <= U1 + U2
  Persamaan 2.13/3.1/3.2 : k = L_ref/n_ref dan L = k*n
  Subbab 2.6.4   : penulisan hasil (satu angka penting)
  Subbab 3.7     : simulasi Monte Carlo (urutan pembangkitan sama dengan pendukung_python/monte_carlo.py)
Satuan: panjang dalam cm, ukuran citra dalam piksel (px).
"""
from __future__ import annotations

import math
import re

import numpy as np

SQRT3 = math.sqrt(3.0)
SQRT2 = math.sqrt(2.0)

# Nilai studi kasus pada makalah. status: aktual = data pengamatan kelompok; asumsi = asumsi penyusun.
PAPER = {
    "L_ref": 20.0, "n_ref": 1178.0, "n": 1276.0,       # data aktual (makalah, Tabel 4.1)
    "nst_mm": 1.0, "edge_px": 0.5,                       # asumsi (Subbab 3.6)
    "M": 1_000_000, "seed": 20261208,                    # pengaturan simulasi (Subbab 3.7)
    "Z_list": [20.0, 30.0, 40.0, 60.0], "dZ_list": [0.5, 1.0, 2.0],   # skenario (Tabel 4.5)
    "Zs_list": [20.0, 30.0, 40.0, 60.0],                                  # skenario (Tabel 4.6)
    "f_mm": 4.0, "pitch_um": 1.4, "s_max": 3,                          # skenario (Tabel 4.4, 4.6)
    "dasar": "maks",
}
# Pembanding pada Tabel 4.7: pembacaan manual panjang buku pada foto (bukan pengukuran langsung pada buku).
PAPER_MANUAL = {"L": 21.2, "nst_mm": 2.0, "aktual": True}   # U = ½ × 2 mm = 0,1 cm (taksiran pembacaan dari foto)

# Spesifikasi kolom: dipakai server untuk validasi dan klien untuk membangun formulir.
FIELDS = [
    dict(key="L_ref", label="Panjang penggaris acuan L_ref", unit="cm", group="data", kind="number", min=0, max=1000, minExclusive=True, status="aktual",
         help="Panjang sebenarnya penggaris acuan (makalah: 20 cm, skala 0–20 cm)."),
    dict(key="n_ref", label="Panjang penggaris pada citra n_ref", unit="piksel", group="data", kind="number", min=0, max=100000, minExclusive=True, status="aktual",
         help="Jumlah piksel panjang penggaris pada citra (makalah: 1.178 px)."),
    dict(key="n", label="Panjang buku pada citra n", unit="piksel", group="data", kind="number", min=0, max=100000, minExclusive=True, status="aktual",
         help="Jumlah piksel panjang buku pada citra (makalah: 1.276 px)."),
    dict(key="nst_mm", label="Skala terkecil penggaris (NST)", unit="mm", group="asumsi", kind="number", min=0, max=100, minExclusive=True, status="asumsi",
         help="Ketidakpastian pembacaan = setengah NST (makalah: 1 mm, jadi 0,05 cm)."),
    dict(key="edge_px", label="Ketidakpastian posisi satu tepi (±)", unit="piksel", group="asumsi", kind="number", min=0, max=50, minExclusive=False, status="asumsi",
         help="Setengah lebar distribusi persegi panjang tiap tepi (makalah: 0,5 px, sehingga panjang n berketidakpastian ±1 px)."),
    dict(key="M", label="Jumlah percobaan Monte Carlo M", unit="kali", group="mc", kind="int", min=1000, max=2000000, status="pengaturan",
         help="Makalah memakai 1.000.000 percobaan."),
    dict(key="seed", label="Bibit acak (seed)", unit="", group="mc", kind="int", min=0, max=2**31 - 1, status="pengaturan",
         help="Bibit tetap agar simulasi dapat diulang (makalah: 20261208)."),
    dict(key="Z_list", label="Jarak kamera Z (daftar)", unit="cm", group="skenario", kind="list", min=0, max=10000, minExclusive=True, maxItems=8, status="skenario",
         help="Pisahkan dengan titik koma atau spasi, mis. 30; 40; 50 (desimal boleh koma). Skenario hipotetis untuk Tabel 4.5 (makalah: 20, 30, 40, 60)."),
    dict(key="dZ_list", label="Selisih kedalaman ΔZ (daftar)", unit="cm", group="skenario", kind="list", min=0, max=100, minExclusive=False, maxItems=8, status="skenario",
         help="Selisih jarak permukaan atas buku terhadap penggaris. Skenario hipotetis."),
    dict(key="Zs_list", label="Jarak Z untuk faktor konversi model", unit="cm", group="skenario", kind="list", min=0, max=10000, minExclusive=True, maxItems=8, status="skenario",
         help="Daftar jarak untuk Tabel 4.6 (makalah: 20, 30, 40, 60). Skenario hipotetis."),
    dict(key="f_mm", label="Panjang fokus nominal f", unit="mm", group="skenario", kind="number", min=0, max=1000, minExclusive=True, status="skenario",
         help="Contoh: 4 mm (ponsel yang diuji Patonis, 2024). Bukan data kamera kelompok."),
    dict(key="pitch_um", label="Ukuran piksel sensor p", unit="µm", group="skenario", kind="number", min=0, max=100, minExclusive=True, status="skenario",
         help="Contoh: 1,4 µm. Bukan data kamera kelompok."),
    dict(key="s_max", label="Rentang pergeseran piksel ±s", unit="px", group="skenario", kind="int", min=1, max=20, status="skenario",
         help="Rentang pergeseran piksel pada analisis sensitivitas (makalah: ±3)."),
    dict(key="dasar", label="Dasar ketidakpastian yang dilaporkan", unit="", group="lapor", kind="select", options=["maks", "U"], status="pengaturan",
         help="Makalah melaporkan batas maksimum (kasus terburuk). Pilihan lain: U diperluas k = 2."),
]
_FIELD = {f["key"]: f for f in FIELDS}


# ------------------------------------------------------------------ validasi
def _to_float(v):
    if v is None or isinstance(v, bool):
        raise ValueError("wajib diisi")
    if isinstance(v, str):
        v = v.strip().replace(",", ".")
        if v == "":
            raise ValueError("wajib diisi")
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ValueError("harus berupa angka")
    if not math.isfinite(x):
        raise ValueError("harus berupa angka berhingga")
    return x


def _check_range(x, f):
    lo, hi = f["min"], f["max"]
    if f.get("minExclusive") and not x > lo:
        raise ValueError(f"harus lebih besar dari {lo:g}")
    if not f.get("minExclusive") and x < lo:
        raise ValueError(f"harus ≥ {lo:g}")
    if x > hi:
        raise ValueError(f"harus ≤ {hi:g}")


def _parse_list(v, f):
    """Pemisah: titik koma, spasi, atau koma+spasi. Satu token dengan >= 2 koma dipecah menurut koma.
    Satu koma di dalam token dianggap koma desimal (mis. "0,5")."""
    if isinstance(v, str):
        parts = []
        for tok in [t for t in re.split(r"\s*;\s*|,\s+|\s+", v.strip()) if t != ""]:
            parts += [x for x in tok.split(",") if x != ""] if tok.count(",") >= 2 else [tok]
    elif isinstance(v, (list, tuple)):
        parts = list(v)
    else:
        raise ValueError("harus berupa daftar angka")
    if not parts:
        raise ValueError("minimal satu nilai")
    if len(parts) > f["maxItems"]:
        raise ValueError(f"maksimal {f['maxItems']} nilai")
    out = []
    for p in parts:
        x = _to_float(p)
        _check_range(x, f)
        out.append(x)
    return out


def validasi(raw):
    """Mengembalikan (params_bersih, errors). Kolom yang tidak dikirim memakai nilai makalah."""
    raw = raw if isinstance(raw, dict) else {}
    p, err = {}, {}
    for f in FIELDS:
        k = f["key"]
        v = raw.get(k, PAPER[k])
        try:
            if f["kind"] == "number":
                x = _to_float(v); _check_range(x, f); p[k] = x
            elif f["kind"] == "int":
                x = _to_float(v)
                if x != int(x):
                    raise ValueError("harus bilangan bulat")
                x = int(x); _check_range(x, f); p[k] = x
            elif f["kind"] == "list":
                p[k] = _parse_list(v, f)
            elif f["kind"] == "select":
                if v not in f["options"]:
                    raise ValueError("pilihan tidak valid")
                p[k] = v
        except ValueError as e:
            err[k] = str(e)
    if not err:  # validasi lintas-kolom
        if p["n_ref"] <= 2 * p["edge_px"]:
            err["n_ref"] = "harus lebih besar dari 2 × ketidakpastian tepi"
        if p["n"] <= 2 * p["edge_px"]:
            err["n"] = "harus lebih besar dari 2 × ketidakpastian tepi"
        if max(p["dZ_list"]) >= min(p["Z_list"]):
            err["dZ_list"] = "setiap ΔZ harus lebih kecil daripada Z terkecil"
    return p, err


def validasi_manual(raw):
    """Data ukur manual (opsional). None bila kosong. Mengembalikan (data, errors)."""
    if not isinstance(raw, dict) or raw.get("L") in (None, ""):
        return None, {}
    err, d = {}, {}
    try:
        d["L"] = _to_float(raw["L"]); _check_range(d["L"], dict(min=0, max=1000, minExclusive=True))
    except ValueError as e:
        err["manual_L"] = str(e)
    try:
        d["nst_mm"] = _to_float(raw.get("nst_mm", 1.0)); _check_range(d["nst_mm"], dict(min=0, max=100, minExclusive=True))
    except ValueError as e:
        err["manual_nst_mm"] = str(e)
    d["aktual"] = bool(raw.get("aktual", False))
    return (None if err else d), err


# ------------------------------------------------------------------ penulisan hasil (Subbab 2.6.4)
def laporkan(x, delta, sig=1):
    """Ketidakpastian ditulis dengan `sig` angka penting; nilai dibulatkan ke desimal yang sama."""
    d_r = float(f"{delta:.{sig}g}")
    exp = int(f"{d_r:e}".split("e")[1])
    dec = max(0, sig - 1 - exp)
    x_r = round(x, dec)
    fmt = lambda v: f"{v:.{dec}f}".replace(".", ",")
    return dict(nilai=x_r, delta=round(d_r, dec), desimal=dec, teks=f"{fmt(x_r)} ± {fmt(d_r)}")


# ------------------------------------------------------------------ analisis utama
def analisis(p):
    L_ref, n_ref, n = p["L_ref"], p["n_ref"], p["n"]
    k = L_ref / n_ref
    L = k * n
    e = p["edge_px"]
    dLref = p["nst_mm"] / 10.0 / 2.0            # cm (setengah NST)
    dn = 2.0 * e                                 # px (dua tepi)
    nama = ["L_ref", "n", "n_ref"]
    satuan_c = ["", "cm/px", "cm/px"]
    c = [n / n_ref, L_ref / n_ref, -L_ref * n / n_ref ** 2]
    maks = [dLref, dn, dn]
    u = [dLref / SQRT3, SQRT2 * e / SQRT3, SQRT2 * e / SQRT3]
    nilai = [L_ref, n, n_ref]
    sat_nilai = ["cm", "px", "px"]
    sat_maks = ["cm", "px", "px"]
    kontrib_maks = [abs(ci) * mi for ci, mi in zip(c, maks)]
    kontrib_u2 = [(ci * ui) ** 2 for ci, ui in zip(c, u)]
    worst = sum(kontrib_maks)
    u2 = sum(kontrib_u2)
    uc = math.sqrt(u2)
    U = 2.0 * uc
    share = [100.0 * t / u2 if u2 > 0 else 0.0 for t in kontrib_u2]
    rel = [100.0 * dLref / L_ref, 100.0 * dn / n_ref, 100.0 * dn / n]   # Persamaan 3.3 (urutan L_ref, n_ref, n)
    rel_total = sum(rel)
    d2 = 2.0 * L_ref * n / n_ref ** 3
    orde2 = 0.5 * d2 * dn ** 2
    delta_lapor = worst if p["dasar"] == "maks" else U
    rows = [dict(nama=nama[i], nilai=nilai[i], sat_nilai=sat_nilai[i], maks=maks[i], sat_maks=sat_maks[i], c=c[i], sat_c=satuan_c[i],
                 kontrib_maks=kontrib_maks[i], u=u[i], kontrib_u=math.sqrt(kontrib_u2[i]), share=share[i]) for i in range(3)]
    return dict(
        k=k, L=L, L_mm=L * 10.0, dLref=dLref, dn=dn, anggaran=rows,
        rel_komponen=dict(L_ref=rel[0], n_ref=rel[1], n=rel[2]), rel_total=rel_total,
        worst=worst, uc=uc, U=U, rel_worst_pct=100.0 * worst / L,
        d2=d2, orde2=orde2, rasio_orde2=(worst / orde2 if orde2 > 0 else None),
        uc_tanpa_tepi=math.sqrt(kontrib_u2[0]), turun_tanpa_tepi_pct=100.0 * (1 - math.sqrt(kontrib_u2[0]) / uc) if uc > 0 else 0.0,
        dasar=p["dasar"], lapor=laporkan(L, delta_lapor), lapor_maks=laporkan(L, worst), lapor_U=laporkan(L, U),
        piksel_per_mm=n_ref / (L_ref * 10.0), mm_per_piksel=10.0 * k,
    )


def pergeseran(p, s_max):
    k, L = p["L_ref"] / p["n_ref"], p["L_ref"] / p["n_ref"] * p["n"]
    rows = []
    for s in list(range(-s_max, 0)) + list(range(1, s_max + 1)):
        if p["n"] + s <= 0 or p["n_ref"] + s <= 0:
            continue
        Ln = k * (p["n"] + s)
        Lr = p["L_ref"] / (p["n_ref"] + s) * p["n"]
        rows.append(dict(s=s, L_n=Ln, dL_n=Ln - L, L_nref=Lr, dL_nref=Lr - L))
    return rows


def skenario_kedalaman(p, L):
    rows = []
    for Z in p["Z_list"]:
        cel = []
        for dz in p["dZ_list"]:
            rel = dz / Z
            cel.append(dict(dZ=dz, rel_pct=100.0 * rel, abs_cm=L * rel))
        rows.append(dict(Z=Z, sel=cel))
    return rows


def model_skala(p, L):
    rows = []
    for Z in p["Zs_list"]:
        k_mm = Z * 10.0 * p["pitch_um"] / 1000.0 / p["f_mm"]
        rows.append(dict(Z=Z, k_mm=k_mm, px_L=L * 10.0 / k_mm))
    return rows


# ------------------------------------------------------------------ Monte Carlo (Subbab 3.7)
def monte_carlo(p, M=None, seed=None, nbins=60):
    M = int(p["M"] if M is None else M)
    seed = int(p["seed"] if seed is None else seed)
    a_L, a_e = p["nst_mm"] / 10.0 / 2.0, p["edge_px"]
    rng = np.random.default_rng(seed)
    Lr = p["L_ref"] + rng.uniform(-a_L, a_L, M)
    nr = p["n_ref"] + rng.uniform(-a_e, a_e, M) - rng.uniform(-a_e, a_e, M)
    nn = p["n"] + rng.uniform(-a_e, a_e, M) - rng.uniform(-a_e, a_e, M)
    Ls = Lr * nn / nr
    L0 = p["L_ref"] / p["n_ref"] * p["n"]
    lo, hi = np.percentile(Ls, [2.5, 97.5])
    base = analisis(p)
    counts, edges = np.histogram(Ls, bins=nbins)
    dens = counts / (counts.sum() * (edges[1] - edges[0]))
    delta_lapor = base["lapor"]["delta"]
    return dict(
        M=M, seed=seed, mean=float(Ls.mean()), std=float(Ls.std(ddof=1)), lo=float(lo), hi=float(hi), half=float((hi - lo) / 2),
        min=float(Ls.min()), max=float(Ls.max()), dev_min=float(L0 - Ls.min()), dev_max=float(Ls.max() - L0),
        dalam_worst_pct=float(100.0 * np.mean(np.abs(Ls - L0) <= base["worst"] + 1e-12)),
        dalam_lapor_pct=float(100.0 * np.mean(np.abs(Ls - L0) <= delta_lapor + 1e-12)),
        hist=dict(edges=[float(v) for v in edges], counts=[int(v) for v in counts], density=[float(v) for v in dens]),
    )


def perbandingan(base, mc):
    """Kalkulus (diferensial total) versus Monte Carlo."""
    uc, std = base["uc"], mc["std"]
    sel_std = 100.0 * (std - uc) / uc if uc > 0 else 0.0
    rows = [
        dict(nama="Ketidakpastian standar", kalkulus=uc, mc=std, selisih_pct=sel_std, ket="u_c (Persamaan 2.7) vs simpangan baku Monte Carlo"),
        dict(nama="Setengah lebar interval 95%", kalkulus=base["U"], mc=mc["half"], selisih_pct=100.0 * (mc["half"] - base["U"]) / base["U"], ket="U = 2·u_c (k = 2) vs (P97,5 − P2,5)/2"),
        dict(nama="Simpangan maksimum", kalkulus=base["worst"], mc=max(mc["dev_min"], mc["dev_max"]), selisih_pct=100.0 * (max(mc["dev_min"], mc["dev_max"]) - base["worst"]) / base["worst"], ket="Batas maksimum (Persamaan 2.6) vs simpangan ekstrem simulasi"),
        dict(nama="Bias rata-rata", kalkulus=0.0, mc=mc["mean"] - base["L"], selisih_pct=None, ket="Rata-rata simulasi dikurangi nilai hitung L"),
    ]
    ok = abs(sel_std) <= 5.0
    return dict(baris=rows, std_cocok=ok,
                kesimpulan=("Hampiran linear terkonfirmasi: simpangan baku Monte Carlo berselisih " f"{abs(sel_std):.2f}".replace(".", ",") + "% dari u_c." if ok else
                            f"Selisih {abs(sel_std):.1f}".replace(".", ",") + "% > 5%: periksa linearitas model atau naikkan M."))


def banding_manual(base, manual):
    """Persamaan 2.9. Memakai hasil yang dilaporkan (dibulatkan) seperti pada Tabel 4.7 makalah."""
    if manual is None:
        return dict(status="belum_ada_data")
    L_cv, d_cv = base["lapor"]["nilai"], base["lapor"]["delta"]
    U_m = manual["nst_mm"] / 10.0 / 2.0
    selisih, batas = abs(L_cv - manual["L"]), d_cv + U_m
    return dict(status="konsisten" if selisih <= batas + 1e-9 else "belum_konsisten", L_cv=L_cv, d_cv=d_cv, L_manual=manual["L"], U_manual=U_m,
                selisih=selisih, batas=batas, selisih_tak_dibulatkan=abs(base["L"] - manual["L"]), aktual=manual["aktual"])


# ------------------------------------------------------------------ status data (aktual / asumsi / skenario)
STATUS_LABEL = {
    "aktual": "Data aktual (makalah)", "asumsi": "Asumsi (makalah)", "skenario": "Skenario simulasi", "pengaturan": "Pengaturan",
    "pengguna": "Input pengguna (bukan data makalah)", "deteksi": "Hasil deteksi foto pengguna", "sintetis": "Skenario: citra sintetis",
    "kosong": "Belum diisi", "manual_aktual": "Data aktual (dinyatakan pengguna)", "manual_belum": "Input pengguna (belum dinyatakan aktual)",
}


def status_parameter(p, sumber=None, manual=None):
    sumber = sumber or {}
    out = {}
    for f in FIELDS:
        k = f["key"]
        if f["status"] in ("skenario", "pengaturan"):
            out[k] = f["status"]
        elif sumber.get(k) in ("deteksi", "sintetis"):
            out[k] = sumber[k]
        elif p[k] == PAPER[k]:
            out[k] = f["status"]
        else:
            out[k] = "pengguna"
    out["manual"] = "kosong" if manual is None else ("manual_aktual" if manual["aktual"] else "manual_belum")
    return out


def sesuai_makalah(p):
    return all(p[k] == PAPER[k] for k in ("L_ref", "n_ref", "n", "nst_mm", "edge_px"))


# ------------------------------------------------------------------ verifikasi terhadap angka makalah
def _cek(label, hitung, makalah, dec, kel, fmt=None):
    ok = abs(round(hitung, dec) - makalah) < 1e-9
    f = fmt or (lambda v: f"{v:.{dec}f}".replace(".", ","))
    return dict(label=label, hitung=f(round(hitung, dec)), makalah=f(makalah), lulus=bool(ok), kel=kel)


def verifikasi(p, base, geser, skenario, skala, mc):
    """Daftar pemeriksaan terhadap angka yang tercetak pada makalah. None bila parameter bukan data makalah."""
    if not sesuai_makalah(p):
        return None
    r = base["anggaran"]
    v = [
        _cek("Faktor konversi k (cm/px) — Tabel 4.1", base["k"], 0.0169779, 7, "Perhitungan"),
        _cek("Panjang buku L (cm) — Tabel 4.1", base["L"], 21.6638, 4, "Perhitungan"),
        _cek("∂L/∂L_ref — Pers. 3.4", r[0]["c"], 1.08319, 5, "Sensitivitas"),
        _cek("∂L/∂n (cm/px) — Pers. 3.5", r[1]["c"], 0.0169779, 7, "Sensitivitas"),
        _cek("∂L/∂n_ref (cm/px) — Pers. 3.6", r[2]["c"], -0.018390, 6, "Sensitivitas"),
        _cek("|c|·Δ untuk L_ref (cm) — Tabel 4.2", r[0]["kontrib_maks"], 0.0542, 4, "Ketidakpastian"),
        _cek("|c|·Δ untuk n (cm) — Tabel 4.2", r[1]["kontrib_maks"], 0.0170, 4, "Ketidakpastian"),
        _cek("|c|·Δ untuk n_ref (cm) — Tabel 4.2", r[2]["kontrib_maks"], 0.0184, 4, "Ketidakpastian"),
        _cek("Ketidakpastian maksimum Δ (cm) — Tabel 4.2", base["worst"], 0.0895, 4, "Ketidakpastian"),
        _cek("Ketidakpastian relatif total (%) — Subbab 4.2", base["rel_total"], 0.41, 2, "Ketidakpastian"),
        _cek("Ketidakpastian standar gabungan u_c (cm)", base["uc"], 0.0329, 4, "Ketidakpastian"),
        _cek("Ketidakpastian diperluas U, k = 2 (cm)", base["U"], 0.066, 3, "Ketidakpastian"),
        _cek("Kontribusi L_ref terhadap u² (%)", r[0]["share"], 90.4, 1, "Ketidakpastian"),
        _cek("Kontribusi n terhadap u² (%)", r[1]["share"], 4.4, 1, "Ketidakpastian"),
        _cek("Kontribusi n_ref terhadap u² (%)", r[2]["share"], 5.2, 1, "Ketidakpastian"),
        _cek("u_c tanpa galat tepi (cm)", base["uc_tanpa_tepi"], 0.0313, 4, "Ketidakpastian"),
        _cek("Turunan kedua ∂²L/∂n_ref² (×10⁻⁵ cm/px²)", base["d2"] * 1e5, 3.12, 2, "Linearitas"),
        dict(label="Hasil dilaporkan — Subbab 4.2", hitung=base["lapor_maks"]["teks"], makalah="21,66 ± 0,09", lulus=base["lapor_maks"]["teks"] == "21,66 ± 0,09", kel="Pelaporan"),
    ]
    byk = {x["s"]: x for x in geser}
    if p["s_max"] >= 3:
        v += [_cek("L bila n + 1 px (cm) — Tabel 4.4", byk[1]["L_n"], 21.6808, 4, "Sensitivitas"),
              _cek("L bila n − 3 px (cm) — Tabel 4.4", byk[-3]["L_n"], 21.6129, 4, "Sensitivitas"),
              _cek("L bila n_ref + 1 px (cm) — Tabel 4.4", byk[1]["L_nref"], 21.6455, 4, "Sensitivitas"),
              _cek("L bila n_ref − 3 px (cm) — Tabel 4.4", byk[-3]["L_nref"], 21.7191, 4, "Sensitivitas")]
    sk = {(row["Z"], c["dZ"]): c for row in skenario for c in row["sel"]}
    if (20.0, 1.0) in sk:
        v += [_cek("Galat kedalaman Z = 20, ΔZ = 1 (%) — Tabel 4.5", sk[(20.0, 1.0)]["rel_pct"], 5.0, 1, "Skenario"),
              _cek("Galat kedalaman Z = 20, ΔZ = 1 (cm) — Tabel 4.5", sk[(20.0, 1.0)]["abs_cm"], 1.08, 2, "Skenario")]
    if (20.0, 2.0) in sk:
        v += [_cek("Galat kedalaman Z = 20, ΔZ = 2 (cm) — Tabel 4.5", sk[(20.0, 2.0)]["abs_cm"], 2.17, 2, "Skenario")]
    if p["f_mm"] == 4.0 and p["pitch_um"] == 1.4:
        sc = {row["Z"]: row for row in skala}
        if 20.0 in sc:
            v += [_cek("k model pada Z = 20 cm (mm/px) — Tabel 4.6", sc[20.0]["k_mm"], 0.070, 3, "Skenario")]
        if 40.0 in sc:
            v += [_cek("k model pada Z = 40 cm (mm/px) — Tabel 4.6", sc[40.0]["k_mm"], 0.140, 3, "Skenario"),
                  _cek("Panjang 21,66 cm tampak pada Z = 40 cm (px) — Tabel 4.6", sc[40.0]["px_L"], 1547.0, 0, "Skenario", fmt=lambda x: f"{x:,.0f}".replace(",", "."))]
    if mc and mc["M"] == PAPER["M"] and mc["seed"] == PAPER["seed"]:
        v += [_cek("Monte Carlo: simpangan baku (cm) — Tabel 4.3", mc["std"], 0.0329, 4, "Monte Carlo"),
              _cek("Monte Carlo: P2,5 (cm) — Tabel 4.3", mc["lo"], 21.606, 3, "Monte Carlo"),
              _cek("Monte Carlo: P97,5 (cm) — Tabel 4.3", mc["hi"], 21.721, 3, "Monte Carlo"),
              _cek("Monte Carlo: setengah lebar 95% (cm)", mc["half"], 0.057, 3, "Monte Carlo"),
              _cek("Monte Carlo: nilai minimum (cm) — Tabel 4.3", mc["min"], 21.576, 3, "Monte Carlo"),
              _cek("Monte Carlo: nilai maksimum (cm) — Tabel 4.3", mc["max"], 21.748, 3, "Monte Carlo")]
    return dict(item=v, lulus=sum(1 for x in v if x["lulus"]), total=len(v), semua_lulus=all(x["lulus"] for x in v), mc_termasuk=any(x["kel"] == "Monte Carlo" for x in v))


CEK_MUTU = [("kamera", "Kamera diposisikan tegak lurus bidang objek"), ("bidang", "Penggaris sebidang dengan permukaan atas buku"),
            ("cahaya", "Pencahayaan merata, tanpa bayangan dan pantulan"), ("catat", "Resolusi citra dan jarak pemotretan dicatat")]


def validasi_mutu(raw):
    """Daftar periksa mutu pemotretan (modul 6 pada Tabel 4.8 makalah). Tidak ada butir yang dianggap sudah dipenuhi secara bawaan."""
    raw = raw if isinstance(raw, dict) else {}
    cek = raw.get("cek") if isinstance(raw.get("cek"), dict) else {}
    out, err = dict(cek={k: bool(cek.get(k, False)) for k, _ in CEK_MUTU}), {}
    for key, bawaan, lo, hi, excl in (("Z", 20.0, 0, 10000, True), ("dZ", 1.0, 0, 100, False)):
        try:
            v = _to_float(raw.get(key, bawaan)); _check_range(v, dict(min=lo, max=hi, minExclusive=excl)); out[key] = v
        except ValueError as e:
            err["mutu_" + key] = str(e)
    if not err and out["dZ"] >= out["Z"]:
        err["mutu_dZ"] = "harus lebih kecil daripada Z"
    return out, err


def mutu(base, m):
    rel = m["dZ"] / m["Z"]
    ab = base["L"] * rel
    x = ab / base["worst"]
    level = "rendah" if x <= 0.5 else ("sedang" if x <= 1.0 else "tinggi")
    teks = {"rendah": "Galat kedalaman kecil dibanding ketidakpastian ±Δ.", "sedang": "Galat kedalaman mendekati ketidakpastian ±Δ.",
            "tinggi": "Galat kedalaman melampaui ketidakpastian ±Δ: letakkan penggaris setinggi permukaan atas buku atau potret dari jarak lebih jauh."}[level]
    return dict(item=[dict(key=k, label=lb, dikonfirmasi=m["cek"][k]) for k, lb in CEK_MUTU], dikonfirmasi=sum(m["cek"].values()), total=len(CEK_MUTU), Z=m["Z"], dZ=m["dZ"],
                rel_pct=100.0 * rel, abs_cm=ab, kali_delta=x, level=level, saran=teks)


def paket_analisis(p, sumber=None, manual=None, mc=None, mutu_in=None):
    """Satu paket hasil lengkap (tanpa Monte Carlo kecuali diberikan)."""
    base = analisis(p)
    geser = pergeseran(p, p["s_max"])
    skenario = skenario_kedalaman(p, base["L"])
    skala = model_skala(p, base["L"])
    return dict(
        params=p, hasil=base, geser=geser, skenario=skenario, skala=skala,
        status=status_parameter(p, sumber, manual), status_label=STATUS_LABEL, sesuai_makalah=sesuai_makalah(p),
        manual=banding_manual(base, manual), verifikasi=verifikasi(p, base, geser, skenario, skala, mc),
        mutu=mutu(base, mutu_in if mutu_in is not None else validasi_mutu({})[0]),
    )
