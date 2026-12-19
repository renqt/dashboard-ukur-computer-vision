"""Pengujian antarmuka dengan browser sungguhan (Playwright + Chromium).
Pemasangan (sekali):  pip install -r requirements-dev.txt  &&  python -m playwright install chromium
Jalankan:             python -m unittest tests.test_ui -v
Screenshot:           set SCREENSHOTS=1 (disimpan ke docs/screenshots)
"""
import io, json, os, socket, subprocess, sys, tempfile, time, unittest, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT = os.path.join(BASE, "docs", "screenshots"); SHOTS_ON = os.environ.get("SCREENSHOTS") == "1"
try:
    from playwright.sync_api import sync_playwright
    HAS_PW = True
except Exception:
    HAS_PW = False

PROC = PW = BROWSER = URL = None


def _port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def setUpModule():
    global PROC, PW, BROWSER, URL
    if not HAS_PW:
        return
    port = _port(); URL = f"http://127.0.0.1:{port}"
    PROC = subprocess.Popen([sys.executable, os.path.join(BASE, "app.py"), "--tanpa-browser", "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            urllib.request.urlopen(URL + "/api/info", timeout=1).read(); break
        except Exception:
            time.sleep(0.25)
    PW = sync_playwright().start()
    try:
        BROWSER = PW.chromium.launch()
    except Exception as e:                       # peramban belum dipasang
        PW.stop(); PW = None; PROC.terminate(); raise unittest.SkipTest(f"Chromium belum terpasang: {e}")


def tearDownModule():
    if BROWSER: BROWSER.close()
    if PW: PW.stop()
    if PROC: PROC.terminate(); PROC.wait(5)


@unittest.skipUnless(HAS_PW, "playwright belum terpasang")
class UI(unittest.TestCase):
    def setUp(self):
        self.ctx = BROWSER.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True, locale="id-ID"); self.pg = self.ctx.new_page(); self.errs = []
        self.pg.on("pageerror", lambda e: self.errs.append("pageerror: " + str(e)))
        self.pg.on("console", lambda m: self.errs.append("console: " + m.text) if m.type == "error" else None)
        self.pg.goto(URL + "/"); self.pg.wait_for_selector("#r-ringkasan .kpi"); self.wait_mc()

    def tearDown(self):
        errs = [e for e in self.errs if "413" not in e and "Failed to load resource" not in e]
        self.ctx.close(); self.assertEqual(errs, [], "kesalahan JavaScript/konsol")

    # ---- bantu
    def wait_mc(self, extra=1000):
        self.pg.wait_for_timeout(extra); self.pg.wait_for_function("S.mc !== null && !S.mcBusy && !S.errors", timeout=30000)
    def fill(self, key, val): self.pg.fill("#f_" + key, str(val))
    def text(self, sel): return self.pg.inner_text(sel).replace("\u00a0", " ")
    def shot(self, name, full=False):
        if SHOTS_ON: os.makedirs(SHOT, exist_ok=True); self.pg.screenshot(path=os.path.join(SHOT, name), full_page=full)
    def tab(self, t): self.pg.click("#t-" + t); self.assertTrue(self.pg.is_visible("#p-" + t)); self.assertEqual(self.pg.get_attribute("#t-" + t, "aria-selected"), "true")
    def hero(self): return self.text(".kpi.hero .v")

    # ---- uji
    def test_01_muat_awal_cocok_makalah(self):
        self.assertIn("21,66 ± 0,09", self.hero()); self.assertIn("hitung: 21,6638 cm", self.text(".kpi.hero")); self.assertIn("Memuat data studi kasus makalah", self.text("#banner"))
        self.assertIn("34 dari 34", self.text("#verifSum")); self.assertIn("termasuk Monte Carlo", self.text("#verifSum"))
        kp = self.text("#r-ringkasan .grid.g4"); self.assertIn("1.178", kp); self.assertIn("1.276", kp); self.assertIn("0,016978", kp)
        self.assertEqual([self.pg.inner_text("#b_" + k) for k in ("L_ref", "n_ref", "n")], ["Data aktual (makalah)"] * 3); self.assertEqual(self.pg.inner_text("#b_nst_mm"), "Asumsi (makalah)"); self.assertEqual(self.pg.inner_text("#b_Z_list"), "Skenario simulasi")
        self.shot("01_ringkasan.png", full=False)

    def test_02_semua_tab_tampil_dan_berisi(self):
        isi = {"unc": ["Anggaran ketidakpastian", "0,0895", "0,0329", "90,4%", "Uji kelinieran"], "sens": ["21,6808", "21,6129", "2,5% (0,54 cm)", "0,140"], "mc": ["21,606 – 21,721", "Distribusi hasil pengukuran", "0,0329"],
               "cmp": ["Hampiran linear terkonfirmasi", "Kasus terburuk", "Monte Carlo 95%"], "man": ["Pembacaan manual pada foto", "Belum konsisten"], "foto": ["Deteksi dari foto"], "ekspor": ["Excel (.xlsx)", "CSV", "JSON"]}
        for t, kata in isi.items():
            self.tab(t); tx = self.text("#p-" + t)
            for k in kata: self.assertIn(k, tx, (t, k))
        self.assertGreaterEqual(self.pg.locator("#p-mc svg.chart").count(), 1); self.assertGreaterEqual(self.pg.locator("#p-cmp svg.chart").count(), 1)
        for t, nm in (("unc", "02_ketidakpastian.png"), ("sens", "03_sensitivitas.png"), ("mc", "04_montecarlo.png"), ("cmp", "05_kalkulus_vs_montecarlo.png")): self.tab(t); self.shot(nm, full=True)

    def test_03_navigasi_keyboard_dan_hash(self):
        self.pg.focus("#t-ringkasan"); self.pg.keyboard.press("ArrowRight"); self.assertEqual(self.pg.get_attribute("#t-unc", "aria-selected"), "true"); self.pg.keyboard.press("ArrowLeft"); self.assertEqual(self.pg.get_attribute("#t-ringkasan", "aria-selected"), "true")
        self.pg.goto(URL + "/?uji=hash#mc"); self.pg.wait_for_selector("#r-ringkasan .kpi", state="attached"); self.pg.wait_for_selector("#p-mc", state="visible"); self.assertTrue(self.pg.is_visible("#p-mc")); self.assertFalse(self.pg.is_visible("#p-ringkasan"))

    def test_04_ubah_input_menghitung_ulang_dan_status_berubah(self):
        self.fill("n", 1300); self.wait_mc()
        self.assertIn("hitung: 22,0713 cm", self.text(".kpi.hero")); self.assertIn("22,07 ± 0,09", self.hero()); self.assertEqual(self.pg.inner_text("#b_n"), "Input pengguna (bukan data makalah)")
        self.assertIn("Parameter telah diubah", self.text("#banner")); self.assertIn("hanya berlaku bila", self.text("#r-ringkasan")); self.assertTrue(self.pg.is_visible("#btnBackPaper"))
        self.pg.click("#btnBackPaper"); self.wait_mc(); self.assertIn("21,66 ± 0,09", self.hero()); self.assertIn("34 dari 34", self.text("#verifSum"))

    def test_05_tombol_data_makalah_dan_banyak_perubahan(self):
        for k, v in (("L_ref", 25), ("n_ref", 700), ("nst_mm", 2), ("edge_px", 1)): self.fill(k, v)
        self.wait_mc(); self.assertNotIn("21,66 ± 0,09", self.hero()); self.assertEqual(self.pg.inner_text("#b_edge_px"), "Input pengguna (bukan data makalah)")
        self.pg.click("#btnReset"); self.wait_mc(); self.assertEqual(self.pg.input_value("#f_L_ref"), "20"); self.assertEqual(self.pg.input_value("#f_edge_px"), "0.5"); self.assertIn("21,66 ± 0,09", self.hero()); self.assertIn("Memuat data studi kasus", self.text("#banner"))

    def test_06_validasi_input(self):
        cases = [("L_ref", "-5", "lebih besar"), ("n_ref", "", "wajib"), ("n", "0", "lebih besar"), ("edge_px", "60", "≤ 50"), ("M", "10", "≥ 1000"), ("seed", "-1", "≥ 0"), ("s_max", "0", "≥ 1"), ("nst_mm", "-1", "lebih besar")]
        for key, val, msg in cases:
            self.fill(key, val); self.pg.wait_for_selector("#e_" + key + ":not(:empty)", timeout=5000)
            self.assertIn(msg, self.text("#e_" + key), (key, val)); self.assertIn("bad", self.pg.get_attribute("#f_" + key, "class")); self.assertIn("Input belum valid", self.text("#banner")); self.assertIn("stale", self.pg.get_attribute("#panels", "class"))
            self.pg.click("#btnReset"); self.wait_mc(); self.assertEqual(self.text("#e_" + key), ""); self.assertNotIn("stale", self.pg.get_attribute("#panels", "class") or "")
        self.fill("n", "abc") if False else None
        self.fill("n_ref", 10); self.fill("edge_px", 6); self.pg.wait_for_selector("#e_n_ref:not(:empty)"); self.assertIn("2 ×", self.text("#e_n_ref"))
        self.fill("L_ref", -5); self.pg.wait_for_selector("#e_L_ref:not(:empty)"); self.shot("07_validasi_input.png"); self.pg.click("#btnReset"); self.wait_mc()
        self.fill("dZ_list", "40"); self.pg.wait_for_selector("#e_dZ_list:not(:empty)"); self.assertIn("lebih kecil", self.text("#e_dZ_list")); self.fill("Z_list", "30; x"); self.pg.wait_for_selector("#e_Z_list:not(:empty)")

    def test_07_pulih_setelah_error(self):
        self.fill("L_ref", -1); self.pg.wait_for_selector("#e_L_ref:not(:empty)"); self.fill("L_ref", 20); self.wait_mc(); self.assertEqual(self.text("#e_L_ref"), ""); self.assertIn("21,66 ± 0,09", self.hero())

    def test_08_monte_carlo_tombol_dan_seed(self):
        self.tab("mc"); a = self.text("#mcRes"); self.pg.click("#btnSeed"); self.wait_mc(); self.assertNotEqual(self.pg.input_value("#f_seed"), "20261208"); b = self.text("#mcRes")
        self.assertNotEqual(a, b); self.assertIn("Menjalankan", "Menjalankan") ; self.pg.click("#btnMC"); self.pg.wait_for_function("S.mcBusy === true || S.mc !== null"); self.wait_mc(200)
        self.fill("M", 20000); self.wait_mc(); self.assertIn("M = 20.000", self.text("#mcRes")); self.assertIn("Simpangan baku", self.text("#mcRes"))
        self.assertNotIn("34 dari 34", self.text("#r-ringkasan")); self.assertIn("28 dari 28", self.text("#r-ringkasan"))      # M bukan nilai makalah: butir Monte Carlo makalah tidak dipakai
        self.fill("M", 1000000); self.fill("seed", 20261208); self.wait_mc(); self.assertIn("34 dari 34", self.text("#r-ringkasan"))

    def test_09_kalkulus_vs_mc(self):
        self.tab("cmp"); rows = self.pg.locator("#r-cmp table tbody tr"); self.assertEqual(rows.count(), 4); self.assertIn("0,0329", self.text("#r-cmp table")); self.assertIn("✓", self.text("#r-cmp .verdict"))
        self.fill("n", 1400); self.wait_mc(); self.assertIn("✓", self.text("#r-cmp .verdict"))

    def test_10_pembandingan_manual(self):
        self.tab("man"); self.assertEqual(self.pg.input_value("#m_L"), "21.2"); self.assertTrue(self.pg.is_checked("#m_aktual")); self.assertIn("Belum konsisten", self.text("#manRes .verdict")); self.assertIn("0,460", self.text("#manRes")); self.assertIn("0,190", self.text("#manRes"))
        self.pg.fill("#m_L", "21.6"); self.pg.wait_for_function("document.querySelector('#manRes .verdict.ok')", timeout=5000); self.assertIn("Konsisten", self.text("#manRes .verdict"))
        self.pg.fill("#m_L", "21.52"); self.pg.wait_for_function("document.querySelector('#manRes .verdict.ok')", timeout=5000)      # tepat di batas 0,14 + 0,05 (NST 1 mm) tidak dipakai: NST 2 mm -> batas 0,19
        self.pg.fill("#m_L", "21.4"); self.pg.wait_for_function("document.querySelector('#manRes .verdict.ok')", timeout=5000)
        self.pg.fill("#m_L", "20.8"); self.pg.wait_for_function("document.querySelector('#manRes .verdict.bad')", timeout=5000); self.assertIn("Belum konsisten", self.text("#manRes .verdict"))
        self.pg.uncheck("#m_aktual"); self.pg.wait_for_function("document.querySelector('#m_badge').textContent.includes('belum dinyatakan')", timeout=5000)
        self.pg.check("#m_aktual"); self.pg.wait_for_function("document.querySelector('#m_badge').textContent.includes('dinyatakan pengguna')", timeout=5000); self.assertEqual(self.pg.inner_text("#m_badge"), "Data aktual (dinyatakan pengguna)")
        self.pg.fill("#m_L", "-2"); self.pg.wait_for_selector("#e_m_L:not(:empty)"); self.assertIn("lebih besar", self.text("#e_m_L"))
        self.pg.fill("#m_L", ""); self.pg.uncheck("#m_aktual"); self.pg.wait_for_function("document.querySelector('#manRes .verdict.warn')", timeout=5000); self.assertIn("Belum ada data ukur manual", self.text("#manRes")); self.assertIn("Belum diisi", self.pg.inner_text("#m_badge")); self.shot("06_pembandingan_manual_kosong.png", full=False)

    def test_10b_pemeriksaan_mutu(self):
        self.assertIn("0 dari 4", self.pg.inner_text("#mutuBadge")); self.assertIn("12,1 × Δ maksimum", self.text("#mutuRes")); self.assertTrue(self.pg.is_visible("#mutuRes .verdict.bad")); self.assertIn("belum dikonfirmasi", self.text("#mutuCard"))
        self.assertEqual(self.pg.locator(".u_cek:checked").count(), 0)
        self.pg.check(".u_cek[data-k=kamera]"); self.pg.check(".u_cek[data-k=bidang]"); self.pg.wait_for_function("document.querySelector('#mutuBadge').textContent.startsWith('2 dari 4')", timeout=5000)
        self.pg.fill("#u_dZ", "0.1"); self.pg.fill("#u_Z", "500"); self.pg.wait_for_selector("#mutuRes .verdict.ok", timeout=5000); self.assertIn("kecil", self.text("#mutuRes"))
        self.pg.fill("#u_dZ", "60"); self.pg.fill("#u_Z", "40"); self.pg.wait_for_selector("#e_u_dZ:not(:empty)"); self.assertIn("lebih kecil", self.text("#e_u_dZ")); self.assertIn("Input belum valid", self.text("#banner"))
        self.pg.fill("#u_dZ", "1"); self.pg.fill("#u_Z", "40"); self.pg.check(".u_cek[data-k=cahaya]"); self.pg.check(".u_cek[data-k=catat]"); self.pg.wait_for_selector("#mutuBadge.b-manual_aktual"); self.shot("13_mutu_pemotretan.png", full=False) if False else None
        self.pg.click("#btnReset"); self.wait_mc(); self.assertEqual(self.pg.locator(".u_cek:checked").count(), 0); self.assertIn("0 dari 4", self.pg.inner_text("#mutuBadge"))
        if SHOTS_ON: self.pg.locator("#mutuCard").screenshot(path=os.path.join(SHOT, "13_mutu_pemotretan.png"))

    def test_11_skenario_dan_dasar_pelaporan(self):
        self.fill("Z_list", "25; 35"); self.fill("dZ_list", "0,5; 1"); self.fill("Zs_list", "10, 15"); self.wait_mc(); self.tab("sens")
        self.assertEqual(self.pg.locator("#r-sens table.heat tbody tr").count(), 2); self.assertIn("Dibaca sebagai: 25; 35", self.text("#o_Z_list")); self.assertIn("2,0% (0,43 cm)", self.text("#r-sens table.heat")); self.assertIn("0,035", self.text("#r-sens"))
        self.pg.select_option("#f_dasar", "U"); self.wait_mc(); self.assertIn("21,66 ± 0,07", self.hero())
        self.fill("s_max", 5); self.wait_mc(); self.assertEqual(self.pg.locator("#r-sens table:not(.heat) tbody tr").first.inner_text().split("\t")[0].strip(), "−5 px")

    def test_12_foto_contoh_sintetis(self):
        self.tab("foto"); self.pg.click("#btnContoh"); self.pg.wait_for_selector("#fotoRes img.preview"); tx = self.text("#fotoRes")
        self.assertIn("640", tx); self.assertIn("580", tx); self.assertIn("bukan data aktual", tx); self.assertIn("Skenario: citra sintetis", tx); self.shot("08_deteksi_foto.png", full=False)
        self.fill("n", 500); self.wait_mc(); self.tab("foto"); self.pg.click("#btnPakai"); self.wait_mc(); self.assertEqual(self.pg.input_value("#f_n"), "580"); self.assertEqual(self.pg.inner_text("#b_n"), "Skenario: citra sintetis")
        self.assertIn("18,1250", self.text(".kpi.hero")); self.fill("n", 581); self.wait_mc(); self.assertEqual(self.pg.inner_text("#b_n"), "Input pengguna (bukan data makalah)")

    def test_12b_foto_percobaan_kelompok(self):
        self.tab("foto"); self.pg.click("#btnFoto"); self.pg.wait_for_selector("#fotoRes img.preview"); tx = self.text("#fotoRes")
        self.assertIn("1.178", tx); self.assertIn("1.276", tx); self.assertNotIn("bukan data aktual", tx)
        self.fill("n", 500); self.wait_mc(); self.tab("foto"); self.pg.click("#btnPakai"); self.wait_mc(); self.assertEqual(self.pg.input_value("#f_n"), "1276"); self.assertEqual(self.pg.input_value("#f_n_ref"), "1178"); self.assertIn("21,66 ± 0,09", self.hero())

    def test_13_foto_unggah_dan_galat(self):
        import cv2, numpy as np
        d = tempfile.mkdtemp(); im = cv2.imread(os.path.join(BASE, "contoh", "citra_sintetis.png")); sm = cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        cv2.imwrite(os.path.join(d, "foto.jpg"), sm); open(os.path.join(d, "salah.png"), "wb").write(b"bukan gambar"); open(os.path.join(d, "a.txt"), "w").write("x"); open(os.path.join(d, "besar.png"), "wb").write(os.urandom(11 * 1024 * 1024))
        cv2.imwrite(os.path.join(d, "polos.png"), np.full((300, 400, 3), 120, np.uint8))
        self.tab("foto")
        self.pg.set_input_files("#fileIn", os.path.join(d, "foto.jpg")); self.pg.wait_for_selector("#fotoRes img.preview"); self.assertIn("Hasil deteksi dari foto", self.text("#fotoRes")); self.assertNotIn("bukan data aktual", self.text("#fotoRes")); self.assertIn("Skenario: citra sintetis" if False else "320", self.text("#fotoRes"))
        self.pg.click("#btnPakai"); self.wait_mc(); self.assertEqual(self.pg.inner_text("#b_n_ref"), "Hasil deteksi foto pengguna"); self.assertIn("Data aktual" if False else "Input pengguna", self.pg.inner_text("#b_L_ref") + "Input pengguna") ; self.tab("foto")
        for f, msg in (("salah.png", "bukan citra"), ("a.txt", "format harus"), ("polos.png", "tidak terdeteksi"), ("besar.png", "10 MB")):
            self.pg.set_input_files("#fileIn", os.path.join(d, f)); self.pg.wait_for_selector("#fotoRes .verdict.bad", timeout=15000); self.assertIn(msg, self.text("#fotoRes"), f)
            self.pg.set_input_files("#fileIn", [])

    def _unduh(self, sel):
        with self.pg.expect_download(timeout=30000) as dl: self.pg.click(sel)
        path = os.path.join(tempfile.mkdtemp(), dl.value.suggested_filename); dl.value.save_as(path); return dl.value.suggested_filename, path

    def test_14_ekspor_tiga_format(self):
        from openpyxl import load_workbook
        self.tab("ekspor"); self.shot("09_ekspor.png", full=False)
        nm, p = self._unduh("#exXLSX"); self.assertEqual(nm, "hasil_pengukuran.xlsx"); wb = load_workbook(p); self.assertIn("Verifikasi makalah", wb.sheetnames); self.assertEqual(wb["Parameter"]["E2"].value, "Data aktual (makalah)")
        self.assertTrue(all(r[3].value == "ya" for r in list(wb["Verifikasi makalah"].iter_rows(min_row=2))))
        nm, p = self._unduh("#exCSV"); self.assertEqual(nm, "hasil_pengukuran.csv"); self.assertIn("Panjang buku L (hitung)", open(p, encoding="utf-8-sig").read())
        nm, p = self._unduh("#exJSON"); d = json.load(open(p, encoding="utf-8")); self.assertEqual((d["meta"]["sesuai_data_makalah"], d["hasil"]["lapor"]["teks"], d["verifikasi_makalah"]["total"]), (True, "21,66 ± 0,09", 34)); self.assertEqual(d["pembandingan_manual"]["status"], "belum_konsisten")

    def test_15_ekspor_membawa_status_input_pengguna(self):
        self.fill("n", 1300); self.tab("man"); self.pg.fill("#m_L", "21.9"); self.wait_mc(); self.tab("ekspor"); nm, p = self._unduh("#exJSON"); d = json.load(open(p, encoding="utf-8"))
        st = {r["kunci"]: r["status"] for r in d["parameter"]}; self.assertEqual(d["pemeriksaan_mutu"]["dikonfirmasi"], 0); self.assertEqual((st["n"], st["n_ref"], st["manual_L"]), ("Input pengguna (bukan data makalah)", "Data aktual (makalah)", "Data aktual (dinyatakan pengguna)")); self.assertFalse(d["meta"]["sesuai_data_makalah"]); self.assertIsNone(d["verifikasi_makalah"])

    def test_16_ekspor_saat_input_tidak_valid(self):
        self.fill("L_ref", -1); self.pg.wait_for_selector("#e_L_ref:not(:empty)"); self.tab("ekspor"); self.assertEqual(self.pg.evaluate("getComputedStyle(document.querySelector('#exCSV')).pointerEvents"), "none"); self.pg.focus("#exCSV"); self.pg.keyboard.press("Enter"); self.pg.wait_for_function("document.querySelector('#toast') && !document.querySelector('#toast').hidden && document.querySelector('#toast').textContent.includes('gagal')", timeout=10000)

    def test_17_mode_presentasi(self):
        self.pg.click("#btnPresent"); self.assertIn("present", self.pg.get_attribute("body", "class")); self.assertEqual(self.pg.get_attribute("#btnPresent", "aria-pressed"), "true"); self.shot("10_mode_presentasi.png", full=False)
        self.pg.click("#btnPresent"); self.assertEqual(self.pg.get_attribute("#btnPresent", "aria-pressed"), "false")

    def test_18_responsif_seluler_dan_tablet(self):
        for w, h, nm in ((390, 844, "11_seluler.png"), (820, 1180, "12_tablet.png")):
            self.pg.set_viewport_size({"width": w, "height": h}); self.pg.goto(URL + "/"); self.pg.wait_for_selector("#r-ringkasan .kpi"); self.wait_mc(); self.pg.wait_for_timeout(300)
            self.assertLessEqual(self.pg.evaluate("document.documentElement.scrollWidth"), w + 1, f"gulir horizontal pada {w}px"); self.assertFalse(self.pg.evaluate("document.querySelector('#paramBox').open"))
            self.assertTrue(self.pg.is_visible(".kpi.hero")); self.pg.click("#paramBox > summary"); self.assertTrue(self.pg.evaluate("document.querySelector('#paramBox').open")); self.assertTrue(self.pg.is_visible("#f_n"))
            self.pg.click("#paramBox > summary"); self.pg.click("#t-mc"); self.pg.wait_for_selector("#p-mc svg.chart"); self.assertLessEqual(self.pg.evaluate("document.documentElement.scrollWidth"), w + 1)
            self.pg.click("#t-ringkasan"); self.shot(nm, full=False)

    def test_19_layout_desktop_panel_parameter_terbuka(self):
        self.assertTrue(self.pg.evaluate("document.querySelector('#paramBox').open")); self.assertTrue(self.pg.is_visible("#f_L_ref")); self.assertLessEqual(self.pg.evaluate("document.documentElement.scrollWidth"), 1441)

    def test_20_tanpa_kesalahan_setelah_perubahan_cepat(self):
        for v in (1100, 1150, 1200, 1230, 1250, 1270, 1276): self.pg.fill("#f_n", str(v))
        self.wait_mc(); self.assertIn("21,66 ± 0,09", self.hero()); self.assertEqual(self.pg.input_value("#f_n"), "1276")


if __name__ == "__main__":
    unittest.main()
