"""Pengujian inti perhitungan: python -m unittest tests.test_core -v"""
import csv, io, json, math, os, re, subprocess, sys, unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(BASE, "pendukung_python"))
import numpy as np
import core, ekspor


def baku(**kw):
    p, e = core.validasi(kw); assert not e, e; return p


class TestMakalah(unittest.TestCase):
    """Angka pada makalah FISIKA_DASAR_FINAL.docx harus muncul dari core."""
    def setUp(self): self.p = baku(); self.h = core.analisis(self.p)

    def test_tabel_4_1(self):
        self.assertAlmostEqual(self.h["k"], 20/1178, 9); self.assertAlmostEqual(self.h["L"], 21.6638, 4)

    def test_tabel_4_2_dan_persamaan_3_4_3_6(self):
        a = self.h["anggaran"]
        self.assertAlmostEqual(a[0]["c"], 1.08319, 5); self.assertAlmostEqual(a[1]["c"], 0.0169779, 7); self.assertAlmostEqual(a[2]["c"], -0.018390, 6)
        self.assertEqual([round(x["kontrib_maks"], 4) for x in a], [0.0542, 0.017, 0.0184])
        self.assertEqual(round(self.h["worst"], 4), 0.0895); self.assertEqual([round(x["share"], 1) for x in a], [90.4, 4.4, 5.2])
        self.assertEqual(round(self.h["uc"], 4), 0.0329); self.assertEqual(round(self.h["U"], 3), 0.066)
        self.assertEqual(round(self.h["rel_total"], 2), 0.41); self.assertEqual(round(self.h["uc_tanpa_tepi"], 4), 0.0313)
        self.assertAlmostEqual(self.h["share"] if False else sum(x["share"] for x in a), 100.0, 9)

    def test_pelaporan(self):
        self.assertEqual(self.h["lapor_maks"]["teks"], "21,66 ± 0,09"); self.assertEqual(self.h["lapor"]["teks"], "21,66 ± 0,09")
        self.assertEqual(self.h["lapor_U"]["teks"], "21,66 ± 0,07")

    def test_linearitas(self):
        self.assertAlmostEqual(self.h["d2"] * 1e5, 3.12, 2)

    def test_tabel_4_4_4_5_4_6(self):
        g = {r["s"]: r for r in core.pergeseran(self.p, 3)}
        self.assertEqual([round(g[s]["L_n"], 4) for s in (-3, -2, -1, 1, 2, 3)], [21.6129, 21.6299, 21.6469, 21.6808, 21.6978, 21.7148])
        self.assertEqual([round(g[s]["L_nref"], 4) for s in (-3, -2, -1, 1, 2, 3)], [21.7191, 21.7007, 21.6822, 21.6455, 21.6271, 21.6088])
        sk = {(r["Z"], c["dZ"]): c for r in core.skenario_kedalaman(self.p, self.h["L"]) for c in r["sel"]}
        self.assertEqual((round(sk[(40, 1)]["rel_pct"], 1), round(sk[(40, 1)]["abs_cm"], 2)), (2.5, 0.54))
        self.assertEqual((round(sk[(30, 2)]["rel_pct"], 1), round(sk[(30, 2)]["abs_cm"], 2)), (6.7, 1.44))
        sc = {r["Z"]: r for r in core.model_skala(self.p, self.h["L"])}
        self.assertEqual([round(sc[z]["k_mm"], 3) for z in (20, 30, 40, 60)], [0.07, 0.105, 0.14, 0.21])
        self.assertEqual([round(sc[z]["px_L"]) for z in (20, 30, 40, 60)], [3095, 2063, 1547, 1032])
        self.assertEqual(round(216.638 / sc[40]["k_mm"]), 1547)

    def test_monte_carlo_tabel_4_3(self):
        mc = core.monte_carlo(self.p)
        self.assertEqual((round(mc["std"], 4), round(mc["lo"], 3), round(mc["hi"], 3), round(mc["half"], 3)), (0.0329, 21.606, 21.721, 0.057))
        self.assertEqual((round(mc["min"], 3), round(mc["max"], 3), round(mc["dev_min"], 3), round(mc["dev_max"], 3)), (21.576, 21.748, 0.088, 0.085))
        self.assertEqual(mc["dalam_worst_pct"], 100.0)

    def test_verifikasi_semua_lulus(self):
        mc = core.monte_carlo(self.p); pk = core.paket_analisis(self.p, mc=mc)
        v = pk["verifikasi"]; self.assertTrue(v["semua_lulus"], [x for x in v["item"] if not x["lulus"]]); self.assertEqual(v["total"], 34)
        self.assertEqual(core.paket_analisis(self.p)["verifikasi"]["total"], 28)

    def test_sama_dengan_skrip_lampiran_b(self):
        """Hasil core harus identik dengan skrip monte_carlo.py (Lampiran B)."""
        out = subprocess.run([sys.executable, os.path.join(BASE, "pendukung_python", "monte_carlo.py")], capture_output=True, text=True, check=True).stdout
        mc = core.monte_carlo(self.p)
        m = re.search(r"MC: rata-rata = ([\d.]+)\s+std = ([\d.]+)", out); self.assertEqual((float(m[1]), float(m[2])), (round(mc["mean"], 4), round(mc["std"], 4)))
        m = re.search(r"interval 95% = ([\d.]+) - ([\d.]+)", out); self.assertEqual((float(m[1]), float(m[2])), (round(mc["lo"], 3), round(mc["hi"], 3)))
        m = re.search(r"c_i = \[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", out); a = self.h["anggaran"]
        self.assertEqual([float(m[i]) for i in (1, 2, 3)], [round(a[0]["c"], 6), round(a[1]["c"], 6), round(a[2]["c"], 6)])
        m = re.search(r"u_c = ([\d.]+) cm; U\(k=2\) = ([\d.]+)", out); self.assertEqual((float(m[1]), float(m[2])), (round(self.h["uc"], 4), round(self.h["U"], 3)))


class TestMetodeLain(unittest.TestCase):
    def test_mc_sesuai_kalkulus_untuk_parameter_lain(self):
        for kw in (dict(n=300, n_ref=500, L_ref=12, nst_mm=0.5, edge_px=1.0, M=200000, seed=7), dict(n=1200, n_ref=900, L_ref=30, nst_mm=2, edge_px=0.25, M=200000, seed=99)):
            p = baku(**kw); h = core.analisis(p); mc = core.monte_carlo(p)
            self.assertLess(abs(mc["std"] - h["uc"]) / h["uc"], 0.02, kw); self.assertLessEqual(mc["max"] - h["L"], h["worst"] + 1e-9); self.assertAlmostEqual(mc["mean"], h["L"], delta=3 * h["uc"] / math.sqrt(200000) * 10)

    def test_seed_dan_reproduksi(self):
        p = baku(M=50000); a, b, c = core.monte_carlo(p, seed=1), core.monte_carlo(p, seed=1), core.monte_carlo(p, seed=2)
        self.assertEqual(a["std"], b["std"]); self.assertNotEqual(a["std"], c["std"])

    def test_skala_linear(self):
        h1, h2 = core.analisis(baku()), core.analisis(baku(L_ref=40))
        self.assertAlmostEqual(h2["L"], 2 * h1["L"], 9)

    def test_dasar_pelaporan(self):
        self.assertEqual(core.analisis(baku(dasar="U"))["lapor"]["teks"], "21,66 ± 0,07")

    def test_laporkan(self):
        self.assertEqual(core.laporkan(16.3125, 0.0989)["teks"], "16,3 ± 0,1")
        self.assertEqual(core.laporkan(16.3125, 0.0996)["teks"], "16,3 ± 0,1")       # pembulatan naik ke orde berikut
        self.assertEqual(core.laporkan(1234.5678, 12.3)["teks"], "1235 ± 10")
        self.assertEqual(core.laporkan(0.5, 0.0004)["teks"], "0,5000 ± 0,0004")
        self.assertEqual(core.laporkan(16.3125, 0.061, sig=2)["teks"], "16,312 ± 0,061")

    def test_banding_manual(self):
        b = core.analisis(baku())
        self.assertEqual(core.banding_manual(b, None)["status"], "belum_ada_data")
        r = core.banding_manual(b, dict(L=21.6, nst_mm=1.0, aktual=False)); self.assertEqual(r["status"], "konsisten"); self.assertAlmostEqual(r["batas"], 0.14, 9)
        bt = 0.14
        self.assertEqual(core.banding_manual(b, dict(L=round(b["lapor"]["nilai"] - bt + 0.001, 4), nst_mm=1.0, aktual=True))["status"], "konsisten")
        self.assertEqual(core.banding_manual(b, dict(L=round(b["lapor"]["nilai"] - bt - 0.001, 4), nst_mm=1.0, aktual=True))["status"], "belum_konsisten")
        r = core.banding_manual(b, dict(core.PAPER_MANUAL)); self.assertEqual((r["status"], round(r["selisih"], 2), round(r["batas"], 2)), ("belum_konsisten", 0.46, 0.19))


class TestValidasi(unittest.TestCase):
    def err(self, **kw): return core.validasi(kw)[1]

    def test_default_valid(self): self.assertEqual(self.err(), {})
    def test_koma_desimal_dan_string(self): p, e = core.validasi({"L_ref": "18,5", "n": "580", "Z_list": "30; 40; 50"}); self.assertEqual((e, p["L_ref"], p["Z_list"]), ({}, 18.5, [30.0, 40.0, 50.0]))
    def test_daftar_campuran_ambigu_dibaca_koma_desimal(self): p, e = core.validasi({"Z_list": "30, 40,50"}); self.assertEqual(p["Z_list"], [30.0, 40.5])   # dashboard menampilkan hasil bacaan agar pengguna dapat memeriksa
    def test_daftar_koma_desimal(self):
        for txt, hasil in (("0,5; 1; 2", [0.5, 1, 2]), ("0,5, 1, 2", [0.5, 1, 2]), ("30,40,50", [30, 40, 50]), ("0,5", [0.5]), ("30 40  50", [30, 40, 50]), ("0.5;1", [0.5, 1])):
            p, e = core.validasi({"dZ_list": txt, "Z_list": "100"}); self.assertEqual((e, p["dZ_list"]), ({}, [float(x) for x in hasil]), txt)
    def test_negatif_nol_kosong(self):
        for k in ("L_ref", "n_ref", "n", "nst_mm"):
            for v in (-1, 0, "", None, "abc", "nan", "inf"): self.assertIn(k, self.err(**{k: v}), (k, v))
    def test_batas_atas(self):
        self.assertIn("L_ref", self.err(L_ref=1001)); self.assertIn("n", self.err(n=100001)); self.assertIn("edge_px", self.err(edge_px=51)); self.assertIn("edge_px", self.err(edge_px=-0.1))
    def test_edge_nol_boleh(self): self.assertEqual(self.err(edge_px=0), {})
    def test_tepi_terlalu_besar(self): self.assertIn("n_ref", self.err(n_ref=10, edge_px=6))
    def test_mc_batas(self):
        for v in (999, 2000001, 1000.5, "x", -5): self.assertIn("M", self.err(M=v), v)
        self.assertEqual(self.err(M=1000), {}); self.assertEqual(self.err(M=2000000), {})
    def test_seed(self):
        for v in (-1, 2**31, 1.5, "a"): self.assertIn("seed", self.err(seed=v), v)
    def test_daftar(self):
        self.assertIn("Z_list", self.err(Z_list="")); self.assertIn("Z_list", self.err(Z_list="30, abc")); self.assertIn("Z_list", self.err(Z_list="0")); self.assertIn("Z_list", self.err(Z_list=",".join(["10"] * 9)))
        self.assertIn("dZ_list", self.err(dZ_list="-1")); self.assertIn("dZ_list", self.err(Z_list="30", dZ_list="30")); self.assertIn("dZ_list", self.err(Z_list="30, 20", dZ_list="25"))
    def test_dasar_dan_smax(self): self.assertIn("dasar", self.err(dasar="x")); self.assertIn("s_max", self.err(s_max=0)); self.assertIn("s_max", self.err(s_max=21)); self.assertEqual(self.err(s_max=20), {})
    def test_input_bukan_dict(self): self.assertEqual(core.validasi(None)[1], {}); self.assertEqual(core.validasi("x")[1], {})
    def test_manual(self):
        self.assertEqual(core.validasi_manual({"L": ""}), (None, {})); self.assertEqual(core.validasi_manual(None), (None, {}))
        self.assertIn("manual_L", core.validasi_manual({"L": "-2"})[1]); self.assertIn("manual_L", core.validasi_manual({"L": "x"})[1]); self.assertIn("manual_nst_mm", core.validasi_manual({"L": "16", "nst_mm": 0})[1])
        d, e = core.validasi_manual({"L": "16,3", "nst_mm": "1", "aktual": True}); self.assertEqual((e, d["L"], d["aktual"]), ({}, 16.3, True))

    def test_ekstrem_tidak_error(self):
        for kw in (dict(n_ref=1, n=100000, edge_px=0.4), dict(L_ref=0.001, n_ref=3, n=3, edge_px=0), dict(L_ref=1000, n_ref=100000, n=3)):
            p, e = core.validasi(kw); self.assertEqual(e, {}, kw); r = core.paket_analisis(p); self.assertTrue(math.isfinite(r["hasil"]["L"]) and r["hasil"]["worst"] > 0)
            mc = core.monte_carlo(baku(**{**kw, "M": 1000})); self.assertTrue(all(math.isfinite(mc[k]) for k in ("mean", "std", "lo", "hi")))


class TestMutu(unittest.TestCase):
    def test_default_tidak_ada_butir_terpenuhi(self):
        m, e = core.validasi_mutu({}); self.assertEqual(e, {}); self.assertFalse(any(m["cek"].values())); r = core.mutu(core.analisis(baku()), m)
        self.assertEqual((r["dikonfirmasi"], r["total"], r["level"]), (0, 4, "tinggi")); self.assertEqual((round(r["rel_pct"], 1), round(r["abs_cm"], 2), round(r["kali_delta"], 1)), (5.0, 1.08, 12.1))
    def test_tingkat(self):
        b = core.analisis(baku()); lv = lambda Z, dZ: core.mutu(b, core.validasi_mutu({"Z": Z, "dZ": dZ})[0])["level"]
        self.assertEqual((lv(500, 0.1), lv(100, 0.3), lv(40, 1)), ("rendah", "sedang", "tinggi"))
    def test_butir_dicentang(self):
        m, _ = core.validasi_mutu({"cek": {"kamera": True, "cahaya": 1, "x": True}}); r = core.mutu(core.analisis(baku()), m); self.assertEqual(r["dikonfirmasi"], 2)
    def test_validasi(self):
        for raw, key in (({"Z": 0}, "mutu_Z"), ({"Z": -3}, "mutu_Z"), ({"dZ": -1}, "mutu_dZ"), ({"Z": 10, "dZ": 10}, "mutu_dZ"), ({"Z": "x"}, "mutu_Z"), ({"Z": 20000}, "mutu_Z")): self.assertIn(key, core.validasi_mutu(raw)[1], raw)
        self.assertEqual(core.validasi_mutu(None)[1], {})


class TestStatusData(unittest.TestCase):
    def test_status_default(self):
        s = core.paket_analisis(baku())["status"]
        self.assertEqual((s["L_ref"], s["n_ref"], s["n"], s["nst_mm"], s["edge_px"], s["Z_list"], s["M"], s["manual"]), ("aktual", "aktual", "aktual", "asumsi", "asumsi", "skenario", "pengaturan", "kosong"))
    def test_diubah_menjadi_pengguna(self):
        pk = core.paket_analisis(baku(n=600)); self.assertEqual(pk["status"]["n"], "pengguna"); self.assertFalse(pk["sesuai_makalah"]); self.assertIsNone(pk["verifikasi"])
        self.assertEqual(core.paket_analisis(baku(nst_mm=2))["status"]["nst_mm"], "pengguna")
    def test_sumber_deteksi_dan_sintetis(self):
        s = core.paket_analisis(baku(), sumber={"n_ref": "sintetis", "n": "deteksi"})["status"]; self.assertEqual((s["n_ref"], s["n"]), ("sintetis", "deteksi"))
    def test_manual_tidak_dianggap_aktual(self):
        b = core.analisis(baku()); m = dict(L=16.3, nst_mm=1.0, aktual=False)
        self.assertEqual(core.paket_analisis(baku(), manual=m)["status"]["manual"], "manual_belum"); self.assertEqual(core.paket_analisis(baku(), manual=dict(m, aktual=True))["status"]["manual"], "manual_aktual")


class TestEkspor(unittest.TestCase):
    def setUp(self):
        self.p = baku(M=20000); self.mc = core.monte_carlo(self.p); self.pk = core.paket_analisis(self.p, mc=self.mc); self.perb = core.perbandingan(self.pk["hasil"], self.mc)
    def test_json(self):
        d = json.loads(ekspor.ke_json(self.pk, self.mc, self.perb)); self.assertTrue(d["meta"]["sesuai_data_makalah"]); self.assertEqual(d["hasil"]["lapor"]["teks"], "21,66 ± 0,09")
        st = {r["kunci"]: r["status"] for r in d["parameter"]}; self.assertEqual((st["n_ref"], st["nst_mm"], st["Z_list"], st["manual_L"]), ("Data aktual (makalah)", "Asumsi (makalah)", "Skenario simulasi", "Belum diisi"))
    def test_csv(self):
        raw = ekspor.ke_csv(self.pk, self.mc, self.perb); self.assertTrue(raw.startswith(b"\xef\xbb\xbf")); rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        self.assertTrue(any(r and r[0] == "L_ref" and r[4] == "Data aktual (makalah)" for r in rows)); self.assertTrue(any(r and r[0] == "Panjang buku L (hitung)" and abs(float(r[1]) - 21.6638) < 1e-3 for r in rows))
    def test_xlsx(self):
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(ekspor.ke_xlsx(self.pk, self.mc, self.perb))); self.assertEqual(wb.sheetnames[:3], ["Ringkasan", "Parameter", "Anggaran"])
        for s in ("MonteCarlo", "Histogram MC", "Kalkulus vs MC", "Verifikasi makalah"): self.assertIn(s, wb.sheetnames)
        self.assertIn("Mutu pemotretan", wb.sheetnames); ws = wb["Parameter"]; self.assertEqual(ws["E2"].value, "Data aktual (makalah)"); self.assertIsInstance(wb["Anggaran"]["B2"].value, (int, float))
    def test_ekspor_tanpa_mc_dan_manual(self):
        pk = core.paket_analisis(baku(n=600), manual=dict(L=16.9, nst_mm=1.0, aktual=False)); from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(ekspor.ke_xlsx(pk, None, None))); self.assertIn("Manual", wb.sheetnames); self.assertNotIn("MonteCarlo", wb.sheetnames); self.assertNotIn("Verifikasi makalah", wb.sheetnames)
        self.assertEqual(wb["Parameter"]["E4"].value, "Input pengguna (bukan data makalah)")


class TestDeteksi(unittest.TestCase):
    def test_citra_sintetis(self):
        import ukur_buku, tempfile
        n_ref, n, k, L = ukur_buku.ukur(os.path.join(BASE, "contoh", "citra_sintetis.png"), os.path.join(tempfile.mkdtemp(), "h.png")); self.assertAlmostEqual(n_ref, 640, 2); self.assertAlmostEqual(n, 580, 2); self.assertAlmostEqual(L, 18.125, 2)
    def test_citra_diperkecil(self):
        import cv2, tempfile, ukur_buku
        d = tempfile.mkdtemp(); im = cv2.imread(os.path.join(BASE, "contoh", "citra_sintetis.png")); sm = cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); cv2.imwrite(os.path.join(d, "a.jpg"), sm)
        n_ref, n, k, L = ukur_buku.ukur(os.path.join(d, "a.jpg"), os.path.join(d, "h.png")); self.assertLessEqual(abs(n_ref - 320), 3); self.assertLessEqual(abs(n - 290), 3); self.assertLess(abs(L - 18.125), 0.2)


if __name__ == "__main__":
    unittest.main()
