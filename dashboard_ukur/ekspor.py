"""ekspor.py - pembuat berkas ekspor (JSON, CSV, XLSX) dari paket hasil core.paket_analisis()."""
from __future__ import annotations

import csv
import datetime as dt
import io
import json

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import core

VERSI = "1.0"


def _param_rows(paket):
    p, st = paket["params"], paket["status"]
    rows = []
    for f in core.FIELDS:
        v = p[f["key"]]
        v = ", ".join(f"{x:g}" for x in v) if isinstance(v, list) else v
        rows.append(dict(kunci=f["key"], parameter=f["label"], nilai=v, satuan=f["unit"], status=core.STATUS_LABEL[st[f["key"]]]))
    m = paket["manual"]
    if m["status"] != "belum_ada_data":
        rows.append(dict(kunci="manual_L", parameter="Hasil ukur manual", nilai=m["L_manual"], satuan="cm", status=core.STATUS_LABEL[st["manual"]]))
    else:
        rows.append(dict(kunci="manual_L", parameter="Hasil ukur manual", nilai="", satuan="cm", status=core.STATUS_LABEL["kosong"]))
    return rows


def _ringkasan(paket, mc):
    h = paket["hasil"]
    r = [
        ("Faktor konversi k", h["k"], "cm/piksel", "Persamaan 3.1"),
        ("Panjang buku L (hitung)", h["L"], "cm", "Persamaan 3.2"),
        ("Hasil dilaporkan", h["lapor"]["teks"], "cm", "Subbab 2.6.4 (dasar: " + ("batas maksimum" if h["dasar"] == "maks" else "U diperluas") + ")"),
        ("Ketidakpastian maksimum Δ", h["worst"], "cm", "Persamaan 2.6"),
        ("Ketidakpastian standar gabungan u_c", h["uc"], "cm", "Persamaan 2.7"),
        ("Ketidakpastian diperluas U (k = 2)", h["U"], "cm", "2·u_c"),
        ("Ketidakpastian relatif (Persamaan 3.3)", h["rel_total"], "%", "Persamaan 3.3"),
    ]
    if mc:
        r += [("Monte Carlo: M", mc["M"], "kali", f"seed {mc['seed']}"), ("Monte Carlo: rata-rata", mc["mean"], "cm", ""),
              ("Monte Carlo: simpangan baku", mc["std"], "cm", ""), ("Monte Carlo: P2,5", mc["lo"], "cm", ""), ("Monte Carlo: P97,5", mc["hi"], "cm", "")]
    m = paket["manual"]
    if m["status"] != "belum_ada_data":
        r += [("Selisih |CV − manual|", m["selisih"], "cm", "Persamaan 2.9"), ("Batas konsistensi U₁ + U₂", m["batas"], "cm", ""), ("Status pembandingan", m["status"], "", "")]
    return r


def ke_dict(paket, mc, perb, waktu=None):
    waktu = waktu or dt.datetime.now().isoformat(timespec="seconds")
    return dict(
        meta=dict(aplikasi="Dashboard Pengukuran Objek Berbasis Computer Vision", versi=VERSI, waktu=waktu,
                  acuan="FISIKA_DASAR_FINAL.docx (Kelompok 8)", sesuai_data_makalah=paket["sesuai_makalah"],
                  catatan="Setiap parameter diberi status: data aktual, asumsi, skenario simulasi, pengaturan, atau input pengguna."),
        parameter=_param_rows(paket), hasil=paket["hasil"], sensitivitas_piksel=paket["geser"], skenario_kedalaman=paket["skenario"],
        model_skala=paket["skala"], pemeriksaan_mutu=paket["mutu"], monte_carlo=mc, perbandingan_kalkulus_mc=perb, pembandingan_manual=paket["manual"], verifikasi_makalah=paket["verifikasi"],
    )


def ke_json(paket, mc, perb):
    d = ke_dict(paket, mc, perb)
    if d["monte_carlo"]:
        d["monte_carlo"] = {k: v for k, v in d["monte_carlo"].items()}
    return json.dumps(d, ensure_ascii=False, indent=2).encode("utf-8")


def ke_csv(paket, mc, perb):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["# Dashboard Pengukuran Objek - ekspor", dt.datetime.now().isoformat(timespec="seconds"), "sesuai data makalah" if paket["sesuai_makalah"] else "parameter diubah pengguna"])
    w.writerow([]); w.writerow(["BAGIAN", "Parameter"]); w.writerow(["kunci", "parameter", "nilai", "satuan", "status"])
    for r in _param_rows(paket):
        w.writerow([r["kunci"], r["parameter"], r["nilai"], r["satuan"], r["status"]])
    w.writerow([]); w.writerow(["BAGIAN", "Ringkasan hasil"]); w.writerow(["besaran", "nilai", "satuan", "rujukan"])
    for r in _ringkasan(paket, mc):
        w.writerow(r)
    w.writerow([]); w.writerow(["BAGIAN", "Anggaran ketidakpastian"]); w.writerow(["masukan", "nilai", "satuan", "delta_maks", "koef_sensitivitas", "sat_koef", "kontribusi_maks_cm", "u_standar", "kontribusi_u_cm", "kontribusi_u2_pct"])
    for a in paket["hasil"]["anggaran"]:
        w.writerow([a["nama"], a["nilai"], a["sat_nilai"], a["maks"], a["c"], a["sat_c"], a["kontrib_maks"], a["u"], a["kontrib_u"], a["share"]])
    w.writerow([]); w.writerow(["BAGIAN", "Sensitivitas pergeseran piksel (cm)"]); w.writerow(["geser_px", "L_bila_n_berubah", "dL", "L_bila_nref_berubah", "dL"])
    for g in paket["geser"]:
        w.writerow([g["s"], g["L_n"], g["dL_n"], g["L_nref"], g["dL_nref"]])
    w.writerow([]); w.writerow(["BAGIAN", "Skenario kedalaman (SKENARIO HIPOTETIS)"]); w.writerow(["Z_cm", "dZ_cm", "galat_relatif_pct", "galat_cm"])
    for row in paket["skenario"]:
        for c in row["sel"]:
            w.writerow([row["Z"], c["dZ"], c["rel_pct"], c["abs_cm"]])
    mu = paket["mutu"]
    w.writerow([]); w.writerow(["BAGIAN", "Pemeriksaan mutu pemotretan (butir yang tidak dicentang = belum dikonfirmasi)"]); w.writerow(["butir", "dikonfirmasi"])
    for it in mu["item"]:
        w.writerow([it["label"], "ya" if it["dikonfirmasi"] else "belum"])
    w.writerow(["Z (cm), skenario", mu["Z"]]); w.writerow(["dZ (cm), skenario", mu["dZ"]]); w.writerow(["galat kedalaman (%)", mu["rel_pct"]]); w.writerow(["galat pada L (cm)", mu["abs_cm"]]); w.writerow(["kali ketidakpastian maksimum", mu["kali_delta"]])
    if perb:
        w.writerow([]); w.writerow(["BAGIAN", "Kalkulus vs Monte Carlo"]); w.writerow(["besaran", "kalkulus", "monte_carlo", "selisih_pct"])
        for b in perb["baris"]:
            w.writerow([b["nama"], b["kalkulus"], b["mc"], b["selisih_pct"] if b["selisih_pct"] is not None else ""])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def ke_xlsx(paket, mc, perb):
    wb = Workbook()
    hfont, hfill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E9C")
    badge = {"Data aktual (makalah)": "D9EAD3", "Asumsi (makalah)": "FFF2CC", "Skenario simulasi": "E4DFEC", "Pengaturan": "EDEDED",
             "Belum diisi": "F4CCCC", "Input pengguna (bukan data makalah)": "CFE2F3"}

    def sheet(nama, header, rows, first=False, status_col=None):
        ws = wb.active if first else wb.create_sheet()
        ws.title = nama
        ws.append(header)
        for c in ws[1]:
            c.font, c.fill, c.alignment = hfont, hfill, Alignment(horizontal="center", vertical="center", wrap_text=True)
        for r in rows:
            ws.append(list(r))
        for i, col in enumerate(ws.columns, 1):
            ws.column_dimensions[get_column_letter(i)].width = min(60, max(12, max(len(str(c.value)) if c.value is not None else 0 for c in col) + 2))
        if status_col:
            for row in ws.iter_rows(min_row=2):
                f = badge.get(str(row[status_col - 1].value))
                if f:
                    row[status_col - 1].fill = PatternFill("solid", fgColor=f)
        ws.freeze_panes = "A2"
        return ws

    sheet("Ringkasan", ["Besaran", "Nilai", "Satuan", "Rujukan"], _ringkasan(paket, mc), first=True)
    sheet("Parameter", ["Kunci", "Parameter", "Nilai", "Satuan", "Status data"], [[r["kunci"], r["parameter"], r["nilai"], r["satuan"], r["status"]] for r in _param_rows(paket)], status_col=5)
    sheet("Anggaran", ["Masukan", "Nilai", "Satuan", "Δ maks", "Koef. sensitivitas", "Sat. koef.", "|c|·Δ (cm)", "u standar", "c·u (cm)", "Kontribusi u² (%)"],
          [[a["nama"], a["nilai"], a["sat_nilai"], a["maks"], a["c"], a["sat_c"], a["kontrib_maks"], a["u"], a["kontrib_u"], a["share"]] for a in paket["hasil"]["anggaran"]])
    sheet("Sensitivitas", ["Pergeseran (px)", "L bila n berubah (cm)", "ΔL (cm)", "L bila n_ref berubah (cm)", "ΔL (cm)"],
          [[g["s"], g["L_n"], g["dL_n"], g["L_nref"], g["dL_nref"]] for g in paket["geser"]])
    sheet("Skenario (hipotetis)", ["Z (cm)", "ΔZ (cm)", "Galat relatif (%)", "Galat pada L (cm)"],
          [[row["Z"], c["dZ"], c["rel_pct"], c["abs_cm"]] for row in paket["skenario"] for c in row["sel"]])
    sheet("Model skala (ilustrasi)", ["Z (cm)", "k model (mm/piksel)", "Panjang L tampak (piksel)"], [[r["Z"], r["k_mm"], r["px_L"]] for r in paket["skala"]])
    mu = paket["mutu"]
    sheet("Mutu pemotretan", ["Butir / besaran", "Nilai"], [[it["label"], "dikonfirmasi" if it["dikonfirmasi"] else "belum dikonfirmasi"] for it in mu["item"]]
          + [["Z (cm) - skenario", mu["Z"]], ["ΔZ (cm) - skenario", mu["dZ"]], ["Galat kedalaman (%)", mu["rel_pct"]], ["Galat pada L (cm)", mu["abs_cm"]], ["Kali Δ maksimum", mu["kali_delta"]], ["Tingkat", mu["level"]]])
    if mc:
        sheet("MonteCarlo", ["Besaran", "Nilai"], [["M", mc["M"]], ["seed", mc["seed"]], ["rata-rata (cm)", mc["mean"]], ["simpangan baku (cm)", mc["std"]], ["P2,5 (cm)", mc["lo"]],
              ["P97,5 (cm)", mc["hi"]], ["setengah lebar 95% (cm)", mc["half"]], ["minimum (cm)", mc["min"]], ["maksimum (cm)", mc["max"]],
              ["% dalam ±Δ maksimum", mc["dalam_worst_pct"]], ["% dalam ±Δ dilaporkan", mc["dalam_lapor_pct"]]])
        sheet("Histogram MC", ["Batas bawah (cm)", "Batas atas (cm)", "Cacah", "Kerapatan"],
              [[mc["hist"]["edges"][i], mc["hist"]["edges"][i + 1], mc["hist"]["counts"][i], mc["hist"]["density"][i]] for i in range(len(mc["hist"]["counts"]))])
    if perb:
        sheet("Kalkulus vs MC", ["Besaran", "Kalkulus", "Monte Carlo", "Selisih (%)", "Keterangan"],
              [[b["nama"], b["kalkulus"], b["mc"], b["selisih_pct"], b["ket"]] for b in perb["baris"]])
    m = paket["manual"]
    if m["status"] != "belum_ada_data":
        sheet("Manual", ["Besaran", "Nilai"], [["L CV dilaporkan (cm)", m["L_cv"]], ["Δ CV (cm)", m["d_cv"]], ["L manual (cm)", m["L_manual"]], ["U manual (cm)", m["U_manual"]],
                                              ["Selisih (cm)", m["selisih"]], ["Batas konsistensi (cm)", m["batas"]], ["Status", m["status"]], ["Data manual dinyatakan aktual", "ya" if m["aktual"] else "belum"]])
    v = paket["verifikasi"]
    if v:
        sheet("Verifikasi makalah", ["Pemeriksaan", "Dihitung dashboard", "Angka makalah", "Lulus"], [[x["label"], x["hitung"], x["makalah"], "ya" if x["lulus"] else "TIDAK"] for x in v["item"]])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


FORMAT = {"json": (ke_json, "application/json", "json"), "csv": (ke_csv, "text/csv; charset=utf-8", "csv"),
          "xlsx": (ke_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx")}
