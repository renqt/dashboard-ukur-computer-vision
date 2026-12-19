"""Pengujian API server (tanpa browser): python -m unittest tests.test_api -v"""
import io, json, os, sys, unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
import cv2, numpy as np
import app as dash


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.c = dash.app.test_client()

    def post(self, url, **kw): return self.c.post(url, **kw)

    def test_halaman_dan_statis(self):
        r = self.c.get("/"); self.assertEqual(r.status_code, 200); self.assertIn(b"Dashboard Pengukuran Objek", r.data); r.close()
        for f in ("app.js", "style.css"):
            r = self.c.get("/static/" + f); self.assertEqual(r.status_code, 200); r.close()

    def test_info(self):
        d = self.c.get("/api/info").get_json(); self.assertTrue(d["ok"]); self.assertEqual(len(d["fields"]), 14); self.assertEqual(d["paper"]["n_ref"], 1178.0)
        self.assertIn("aktual", d["status_label"]); self.assertEqual(set(d["lingkungan"]), {"python", "numpy", "opencv"})

    def test_analisis_default(self):
        d = self.post("/api/analisis", json={}).get_json(); self.assertTrue(d["ok"] and d["sesuai_makalah"]); self.assertEqual(d["hasil"]["lapor"]["teks"], "21,66 ± 0,09")
        self.assertEqual((d["verifikasi"]["lulus"], d["verifikasi"]["total"]), (28, 28)); self.assertEqual(d["manual"]["status"], "belum_ada_data")

    def test_analisis_parameter_berbeda(self):
        d = self.post("/api/analisis", json={"params": {"n": 600}}).get_json(); self.assertFalse(d["sesuai_makalah"]); self.assertAlmostEqual(d["hasil"]["L"], 20/1178*600, 9)
        self.assertIsNone(d["verifikasi"]); self.assertEqual(d["status"]["n"], "pengguna")

    def test_analisis_dengan_manual(self):
        d = self.post("/api/analisis", json={"manual": {"L": "21,6", "nst_mm": 1, "aktual": False}}).get_json(); self.assertEqual(d["manual"]["status"], "konsisten"); self.assertEqual(d["status"]["manual"], "manual_belum")
        d = self.post("/api/analisis", json={"manual": {"L": 22.2, "nst_mm": 1, "aktual": True}}).get_json(); self.assertEqual(d["manual"]["status"], "belum_konsisten"); self.assertEqual(d["status"]["manual"], "manual_aktual")

    def test_analisis_validasi(self):
        r = self.post("/api/analisis", json={"params": {"L_ref": -1, "M": 5, "dZ_list": "x"}}); d = r.get_json(); self.assertEqual(r.status_code, 400); self.assertFalse(d["ok"]); self.assertEqual(set(d["errors"]), {"L_ref", "M", "dZ_list"})
        r = self.post("/api/analisis", json={"manual": {"L": -3}}); self.assertEqual(r.status_code, 400); self.assertIn("manual_L", r.get_json()["errors"])

    def test_mutu(self):
        d = self.post("/api/analisis", json={"mutu": {"cek": {"kamera": True, "bidang": True}, "Z": 50, "dZ": 0.5}}).get_json(); self.assertEqual((d["mutu"]["dikonfirmasi"], d["mutu"]["level"]), (2, "tinggi"))
        d = self.post("/api/analisis", json={}).get_json(); self.assertEqual((d["mutu"]["dikonfirmasi"], d["mutu"]["Z"], d["mutu"]["dZ"]), (0, 20.0, 1.0))
        r = self.post("/api/analisis", json={"mutu": {"Z": 10, "dZ": 20}}); self.assertEqual(r.status_code, 400); self.assertIn("mutu_dZ", r.get_json()["errors"])
        j = json.loads(self.post("/api/ekspor/json", json={"mutu": {"cek": {"catat": True}}}).data); self.assertEqual(j["pemeriksaan_mutu"]["dikonfirmasi"], 1)

    def test_body_bukan_json(self):
        for kw in (dict(data="bukan json", content_type="text/plain"), dict(data="[1,2]", content_type="application/json"), dict(data="{rusak", content_type="application/json")):
            r = self.post("/api/analisis", **kw); self.assertEqual(r.status_code, 400, kw); self.assertIn("permintaan", r.get_json()["errors"])

    def test_montecarlo(self):
        d = self.post("/api/montecarlo", json={}).get_json(); self.assertTrue(d["ok"]); self.assertEqual((round(d["mc"]["std"], 4), round(d["mc"]["lo"], 3), round(d["mc"]["hi"], 3)), (0.0329, 21.606, 21.721))
        self.assertEqual((d["verifikasi"]["lulus"], d["verifikasi"]["total"]), (34, 34)); self.assertTrue(d["perbandingan"]["std_cocok"]); self.assertEqual(len(d["mc"]["hist"]["counts"]), 60); self.assertEqual(sum(d["mc"]["hist"]["counts"]), 1_000_000)

    def test_montecarlo_ubah_M_seed(self):
        a = self.post("/api/montecarlo", json={"params": {"M": 10000, "seed": 5}}).get_json(); b = self.post("/api/montecarlo", json={"params": {"M": 10000, "seed": 6}}).get_json()
        self.assertEqual(a["mc"]["M"], 10000); self.assertNotEqual(a["mc"]["std"], b["mc"]["std"]); 
        # M/seed bukan nilai makalah: pemeriksaan inti tetap berjalan (28 butir) tetapi butir Monte Carlo angka makalah tidak dipakai
        self.assertEqual((a["verifikasi"]["total"], a["verifikasi"]["mc_termasuk"]), (28, False))

    def test_montecarlo_validasi(self):
        r = self.post("/api/montecarlo", json={"params": {"M": 10}}); self.assertEqual(r.status_code, 400)

    def citra(self, ext=".png", img=None):
        img = cv2.imread(os.path.join(BASE, "contoh", "citra_sintetis.png")) if img is None else img; ok, buf = cv2.imencode(ext, img); return io.BytesIO(buf.tobytes())

    def test_deteksi_contoh(self):
        d = self.post("/api/deteksi", data={"contoh": "1"}).get_json(); self.assertTrue(d["ok"] and d["sintetis"]); self.assertEqual((d["n_ref"], d["n"]), (640.0, 580.0)); self.assertTrue(d["gambar"].startswith("data:image/png;base64,"))

    def test_deteksi_unggah_png_jpg(self):
        for ext in (".png", ".jpg"):
            d = self.post("/api/deteksi", data={"file": (self.citra(ext), "foto" + ext)}, content_type="multipart/form-data").get_json(); self.assertTrue(d["ok"], ext); self.assertFalse(d["sintetis"]); self.assertAlmostEqual(d["n_ref"], 640, delta=2); self.assertAlmostEqual(d["n"], 580, delta=2)

    def test_deteksi_galat(self):
        r = self.post("/api/deteksi", data={}, content_type="multipart/form-data"); self.assertEqual(r.status_code, 400); self.assertIn("file", r.get_json()["errors"])
        r = self.post("/api/deteksi", data={"file": (io.BytesIO(b"teks"), "a.txt")}, content_type="multipart/form-data"); self.assertEqual(r.status_code, 400); self.assertIn("format", r.get_json()["errors"]["file"])
        r = self.post("/api/deteksi", data={"file": (io.BytesIO(b"bukan gambar"), "a.png")}, content_type="multipart/form-data"); self.assertEqual(r.status_code, 400); self.assertIn("bukan citra", r.get_json()["errors"]["file"])
        r = self.post("/api/deteksi", data={"file": (self.citra(img=np.full((300, 400, 3), 127, np.uint8)), "polos.png")}, content_type="multipart/form-data"); self.assertEqual(r.status_code, 422); self.assertIn("tidak terdeteksi", r.get_json()["errors"]["file"])
        r = self.post("/api/deteksi", data={"file": (io.BytesIO(os.urandom(11 * 1024 * 1024)), "besar.png")}, content_type="multipart/form-data"); self.assertEqual(r.status_code, 413); self.assertIn("10 MB", r.get_json()["errors"]["file"])

    def test_ekspor_tiga_format(self):
        from openpyxl import load_workbook
        j = self.post("/api/ekspor/json", json={}); self.assertEqual(j.status_code, 200); self.assertIn("hasil_pengukuran.json", j.headers["Content-Disposition"]); d = json.loads(j.data); self.assertTrue(d["meta"]["sesuai_data_makalah"]); self.assertEqual(d["verifikasi_makalah"]["total"], 34)
        c = self.post("/api/ekspor/csv", json={}); self.assertEqual(c.status_code, 200); self.assertTrue(c.mimetype.startswith("text/csv")); self.assertIn("Data aktual (makalah)", c.data.decode("utf-8-sig"))
        x = self.post("/api/ekspor/xlsx", json={"params": {"n": 600}, "manual": {"L": 21.9}}); self.assertEqual(x.status_code, 200); wb = load_workbook(io.BytesIO(x.data)); self.assertIn("Manual", wb.sheetnames); self.assertNotIn("Verifikasi makalah", wb.sheetnames)

    def test_ekspor_galat(self):
        self.assertEqual(self.post("/api/ekspor/pdf", json={}).status_code, 404); r = self.post("/api/ekspor/csv", json={"params": {"n_ref": 0}}); self.assertEqual(r.status_code, 400); self.assertIn("n_ref", r.get_json()["errors"])

    def test_404_json(self):
        r = self.c.get("/tidak-ada"); self.assertEqual(r.status_code, 404); self.assertFalse(r.get_json()["ok"])

    def test_metode_salah(self): self.assertEqual(self.c.get("/api/analisis").status_code, 405)


if __name__ == "__main__":
    unittest.main()
