"""app.py - server dashboard (Flask). Jalankan:  python app.py   lalu buka http://127.0.0.1:8050"""
from __future__ import annotations

import argparse
import base64
import os
import sys
import tempfile
import threading
import uuid
import webbrowser

from flask import Flask, jsonify, request, send_from_directory, Response

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "pendukung_python"))   # memakai ulang ukur_buku.py (Lampiran A makalah)

import cv2                      # noqa: E402
import numpy as np              # noqa: E402
import core                     # noqa: E402
import ekspor                   # noqa: E402
import ukur_buku                # noqa: E402  (tanpa perubahan; tidak ada perhitungan ganda untuk deteksi)

app = Flask(__name__, static_folder=os.path.join(BASE, "static"), static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
app.config["JSON_AS_ASCII"] = False
CONTOH = os.path.join(BASE, "contoh", "citra_sintetis.png")
CONTOH_FOTO = os.path.join(BASE, "contoh", "foto_percobaan.jpg")
EKSTENSI = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}


def galat(errors, kode=400):
    return jsonify(ok=False, errors=errors), kode


def _ambil(body):
    if not isinstance(body, dict):
        return None, None, {}, {"permintaan": "badan permintaan harus berupa JSON"}, None
    p, err = core.validasi(body.get("params"))
    manual, err_m = core.validasi_manual(body.get("manual"))
    mut, err_u = core.validasi_mutu(body.get("mutu"))
    err.update(err_m); err.update(err_u)
    return p, manual, body.get("sumber") or {}, err, mut


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/info")
def info():
    import numpy
    return jsonify(ok=True, fields=core.FIELDS, paper=core.PAPER, paper_manual=core.PAPER_MANUAL, status_label=core.STATUS_LABEL, versi=ekspor.VERSI,
                   lingkungan=dict(python=sys.version.split()[0], numpy=numpy.__version__, opencv=cv2.__version__))


@app.post("/api/analisis")
def api_analisis():
    p, manual, sumber, err, mut = _ambil(request.get_json(silent=True))
    if err:
        return galat(err)
    return jsonify(ok=True, **core.paket_analisis(p, sumber, manual, None, mut))


@app.post("/api/montecarlo")
def api_mc():
    body = request.get_json(silent=True)
    p, manual, sumber, err, mut = _ambil(body)
    if err:
        return galat(err)
    mc = core.monte_carlo(p)
    base = core.analisis(p)
    paket = core.paket_analisis(p, sumber, manual, mc, mut)
    return jsonify(ok=True, mc=mc, perbandingan=core.perbandingan(base, mc), verifikasi=paket["verifikasi"])


@app.post("/api/deteksi")
def api_deteksi():
    contoh = request.form.get("contoh")
    pakai_contoh = contoh == "1"
    tmp = tempfile.mkdtemp(prefix="deteksi_")
    try:
        if contoh in ("1", "foto"):
            src = CONTOH if pakai_contoh else CONTOH_FOTO
        else:
            f = request.files.get("file")
            if f is None or f.filename == "":
                return galat({"file": "pilih berkas citra terlebih dahulu"})
            ext = os.path.splitext(f.filename)[1].lower()
            if ext not in EKSTENSI:
                return galat({"file": "format harus PNG, JPG, BMP, atau WEBP"})
            src = os.path.join(tmp, uuid.uuid4().hex + ext)
            f.save(src)
        img = cv2.imread(src)
        if img is None:
            return galat({"file": "berkas bukan citra yang valid"})
        hasil = os.path.join(tmp, "hasil.png")
        try:
            n_ref, n_buku, _k, _L = ukur_buku.ukur(src, hasil)     # k dan L bawaan program diabaikan; dihitung ulang di core
        except RuntimeError as e:
            return galat({"file": str(e)}, 422)
        with open(hasil, "rb") as fh:
            data = base64.b64encode(fh.read()).decode()
        return jsonify(ok=True, n_ref=round(float(n_ref), 1), n=round(float(n_buku), 1), lebar=int(img.shape[1]), tinggi=int(img.shape[0]),
                       sintetis=pakai_contoh, gambar="data:image/png;base64," + data)
    finally:
        for fn in os.listdir(tmp):
            try:
                os.remove(os.path.join(tmp, fn))
            except OSError:
                pass
        try:
            os.rmdir(tmp)
        except OSError:
            pass


@app.post("/api/ekspor/<fmt>")
def api_ekspor(fmt):
    if fmt not in ekspor.FORMAT:
        return galat({"format": "gunakan json, csv, atau xlsx"}, 404)
    p, manual, sumber, err, mut = _ambil(request.get_json(silent=True))
    if err:
        return galat(err)
    mc = core.monte_carlo(p)
    paket = core.paket_analisis(p, sumber, manual, mc, mut)
    perb = core.perbandingan(paket["hasil"], mc)
    fn, mime, ext = ekspor.FORMAT[fmt]
    data = fn(paket, mc, perb)
    return Response(data, mimetype=mime, headers={"Content-Disposition": f'attachment; filename="hasil_pengukuran.{ext}"'})


@app.errorhandler(413)
def terlalu_besar(_e):
    return galat({"file": "ukuran berkas maksimal 10 MB"}, 413)


@app.errorhandler(404)
def tidak_ada(_e):
    return galat({"permintaan": "alamat tidak ditemukan"}, 404)


@app.errorhandler(500)
def kesalahan(_e):
    return galat({"server": "terjadi kesalahan di server; lihat jendela terminal"}, 500)


def main():
    ap = argparse.ArgumentParser(description="Dashboard Pengukuran Objek Berbasis Computer Vision")
    ap.add_argument("--port", type=int, default=8050)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--tanpa-browser", action="store_true", help="jangan membuka browser otomatis")
    a = ap.parse_args()
    url = f"http://{a.host}:{a.port}"
    print(f"Dashboard berjalan di {url}  (tekan Ctrl+C untuk berhenti)")
    if not a.tanpa_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host=a.host, port=a.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
