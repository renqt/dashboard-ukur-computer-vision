'use strict';
/* Dashboard Pengukuran Objek - antarmuka. Semua perhitungan dilakukan server (core.py); berkas ini hanya menampilkan. */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const nf = (x, d = 2) => { if (!Number.isFinite(x)) return '—'; let s = x.toLocaleString('id-ID', { minimumFractionDigits: d, maximumFractionDigits: d }); if (/^-0(,0*)?$/.test(s)) s = s.slice(1); return s.replace('-', '−'); };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const GROUPS = { data: '1. Data pengamatan', asumsi: '2. Asumsi ketidakpastian', mc: '3. Simulasi Monte Carlo', skenario: '4. Skenario (hipotetis)', lapor: '5. Pelaporan' };
const TABS = [['ringkasan', 'Ringkasan'], ['unc', 'Ketidakpastian'], ['sens', 'Sensitivitas'], ['mc', 'Monte Carlo'], ['cmp', 'Kalkulus vs MC'], ['man', 'Manual'], ['foto', 'Foto'], ['ekspor', 'Ekspor']];
const S = { info: null, paket: null, mc: null, perb: null, verifMC: null, sumber: {}, tab: 'ringkasan', seq: 0, mcSeq: 0, timer: null, mcTimer: null, mcBusy: false, errors: false, foto: null };

// ---------------------------------------------------------------- jaringan
async function postJSON(url, body) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  let d = null; try { d = await r.json(); } catch (e) { d = { ok: false, errors: { server: 'respons tidak valid dari server' } }; }
  return { status: r.status, data: d };
}
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => t.hidden = true, 3200); }

// ---------------------------------------------------------------- formulir
function buildForm() {
  const form = $('#formParams'); let html = '', cur = '';
  for (const f of S.info.fields) {
    if (f.group !== cur) { cur = f.group; html += `<div class="grp">${GROUPS[f.group]}</div>`; }
    const val = Array.isArray(S.info.paper[f.key]) ? S.info.paper[f.key].join(', ').replace(/\./g, ',') : S.info.paper[f.key];
    let inp;
    if (f.kind === 'select') inp = `<select id="f_${f.key}" data-k="${f.key}"><option value="maks">Batas maksimum (makalah)</option><option value="U">U diperluas, k = 2</option></select>`;
    else if (f.kind === 'list') inp = `<input id="f_${f.key}" data-k="${f.key}" type="text" inputmode="decimal" value="${esc(val)}">`;
    else inp = `<input id="f_${f.key}" data-k="${f.key}" type="number" step="${f.kind === 'int' ? 1 : 'any'}" inputmode="${f.kind === 'int' ? 'numeric' : 'decimal'}" value="${val}">`;
    html += `<div class="field"><label for="f_${f.key}">${esc(f.label)} <span class="unit">${esc(f.unit)}</span></label>
      <div class="inp">${inp}<span class="badge" id="b_${f.key}"></span></div><small class="help">${esc(f.help)}</small>${f.kind === 'list' ? `<small class="echo" id="o_${f.key}"></small>` : ''}<small class="err" id="e_${f.key}"></small></div>`;
  }
  form.innerHTML = html;
  $$('#formParams input, #formParams select').forEach(el => el.addEventListener('input', () => {
    if (el.dataset.k === 'n_ref' || el.dataset.k === 'n') delete S.sumber[el.dataset.k];
    schedule();
  }));
}
const params = () => Object.fromEntries(S.info.fields.map(f => [f.key, $('#f_' + f.key).value]));
const manualPayload = () => ({ L: $('#m_L').value, nst_mm: $('#m_nst').value, aktual: $('#m_aktual').checked });
const mutuPayload = () => ({ cek: Object.fromEntries($$('.u_cek').map(c => [c.dataset.k, c.checked])), Z: $('#u_Z').value, dZ: $('#u_dZ').value });
const payload = () => ({ params: params(), sumber: S.sumber, manual: manualPayload(), mutu: mutuPayload() });
function setFields(obj) { for (const [k, v] of Object.entries(obj)) { const el = $('#f_' + k); if (el) el.value = Array.isArray(v) ? v.join(', ').replace(/\./g, ',') : v; } }

// ---------------------------------------------------------------- alur data
function schedule() { clearTimeout(S.timer); S.timer = setTimeout(refresh, 250); }
function showErrors(errors) {
  $$('.err').forEach(e => e.textContent = ''); $$('input,select').forEach(e => e.classList.remove('bad'));
  const keys = Object.keys(errors || {}); const nice = [];
  for (const k of keys) {
    const map = { manual_L: 'm_L', manual_nst_mm: 'm_nst', mutu_Z: 'u_Z', mutu_dZ: 'u_dZ' }; const sid = map[k] || ('f_' + k);
    const el = document.getElementById(sid), er = document.getElementById(map[k] ? 'e_' + sid.slice(0) : 'e_' + k);
    if (el) el.classList.add('bad'); if (er) er.textContent = errors[k]; nice.push(errors[k]);
  }
  return keys.length;
}
async function refresh() {
  const id = ++S.seq;
  const { status, data } = await postJSON('/api/analisis', payload());
  if (id !== S.seq) return;
  if (status !== 200 || !data.ok) {
    S.errors = true; const n = showErrors(data.errors);
    banner('bad', n ? `Input belum valid (${n} kolom). Perbaiki kolom bertanda merah; hasil di bawah belum diperbarui.` : 'Terjadi kesalahan: ' + Object.values(data.errors || {}).join('; '));
    $('#panels').classList.add('stale'); return;
  }
  S.errors = false; showErrors({}); $('#panels').classList.remove('stale');
  S.paket = data; S.verifMC = null;
  const same = JSON.stringify(S.lastMCKey) === JSON.stringify(mcKey());
  if (!same) { S.mc = null; S.perb = null; }
  render(); scheduleMC();
}
const mcKey = () => { const p = S.paket.params; return [p.L_ref, p.n_ref, p.n, p.nst_mm, p.edge_px, p.M, p.seed, p.dasar]; };
function scheduleMC() { clearTimeout(S.mcTimer); S.mcTimer = setTimeout(runMC, 450); }
async function runMC() {
  if (S.errors) return;
  const id = ++S.mcSeq; S.mcBusy = true; renderMC(); renderCmp();
  const { status, data } = await postJSON('/api/montecarlo', payload());
  if (id !== S.mcSeq) return;
  S.mcBusy = false;
  if (status === 200 && data.ok) { S.mc = data.mc; S.perb = data.perbandingan; S.verifMC = data.verifikasi; S.lastMCKey = mcKey(); }
  else toast('Monte Carlo gagal: ' + Object.values(data.errors || {}).join('; '));
  render();
}

// ---------------------------------------------------------------- bantu tampilan
const badge = st => `<span class="badge b-${st}">${esc(S.info.status_label[st] || st)}</span>`;
function banner(kind, text) { const b = $('#banner'); b.className = 'banner ' + kind; b.textContent = text; }
function renderBanner() {
  const P = S.paket;
  if (P.sesuai_makalah) banner('ok', 'Memuat data studi kasus makalah: L_ref = 20 cm, n_ref = 1.178 px, n = 1.276 px (data aktual; foto percobaan, skala penggaris 0–20 cm) dengan asumsi ketidakpastian ±0,5 mm dan ±1 px (Subbab 3.6). Angka dapat dicocokkan dengan makalah.');
  else banner('warn', 'Parameter telah diubah dari data makalah. Hasil di bawah adalah perhitungan untuk input Anda, bukan angka yang tercetak pada makalah.');
}
function render() { renderBanner(); renderRingkasan(); renderMutu(); renderUnc(); renderSens(); renderMC(); renderCmp(); renderMan(); }

// ---------------------------------------------------------------- grafik SVG
const C = { blue: '#1f4e9c', light: '#9db8e0', pale: '#c9d6ea', red: '#b03a2e', green: '#2e8b57', grey: '#8a94a3', ink: '#38455a' };
function ticks(lo, hi, n = 5) { const out = []; for (let i = 0; i <= n; i++) out.push(lo + (hi - lo) * i / n); return out; }
function svgBars(items, { max = 100, unit = '%', label = 'Grafik batang' } = {}) {
  const W = 720, rowH = 40, H = items.length * rowH + 40, L = 260, R = 70, w = W - L - R;
  let g = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">`;
  for (const t of ticks(0, max, 5)) { const x = L + w * t / max; g += `<line x1="${x}" x2="${x}" y1="8" y2="${H - 28}" stroke="#e3e8f0"/><text x="${x}" y="${H - 10}" font-size="12" text-anchor="middle">${nf(t, 0)}</text>`; }
  items.forEach((it, i) => { const y = 14 + i * rowH, bw = Math.max(1, w * it.value / max);
    g += `<text x="${L - 10}" y="${y + 19}" font-size="13" text-anchor="end">${esc(it.label)}</text><rect x="${L}" y="${y}" width="${bw}" height="26" rx="4" fill="${it.color}"><title>${esc(it.label)}: ${nf(it.value, 1)}${unit}</title></rect><text x="${L + bw + 8}" y="${y + 19}" font-size="13" font-weight="700">${nf(it.value, 1)}${unit}</text>`; });
  return g + `<text x="${L + w / 2}" y="${H - 0}" font-size="12" text-anchor="middle" fill="#5b6778"> </text></svg>`;
}
function svgHist(mc, P) {
  const h = mc.hist, L0 = P.hasil.L, wc = P.hasil.worst, W = 720, H = 330, m = { l: 66, r: 16, t: 34, b: 46 };
  const xmin = Math.min(h.edges[0], L0 - wc) - 0.005, xmax = Math.max(h.edges[h.edges.length - 1], L0 + wc) + 0.005, ymax = Math.max(...h.density) * 1.18;
  const X = v => m.l + (W - m.l - m.r) * (v - xmin) / (xmax - xmin), Y = v => H - m.b - (H - m.t - m.b) * v / ymax;
  let g = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Histogram hasil simulasi Monte Carlo panjang buku">`;
  for (const t of ticks(0, ymax, 4)) g += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(t)}" y2="${Y(t)}" stroke="#e3e8f0"/><text x="${m.l - 6}" y="${Y(t) + 4}" font-size="11" text-anchor="end">${nf(t, 1)}</text>`;
  g += `<rect x="${X(mc.lo)}" y="${m.t}" width="${X(mc.hi) - X(mc.lo)}" height="${H - m.t - m.b}" fill="${C.green}" opacity=".16"><title>Interval cakupan 95%: ${nf(mc.lo, 3)} – ${nf(mc.hi, 3)} cm</title></rect>`;
  h.counts.forEach((c, i) => { const x0 = X(h.edges[i]), x1 = X(h.edges[i + 1]); g += `<rect x="${x0}" y="${Y(h.density[i])}" width="${Math.max(0.5, x1 - x0 - 0.5)}" height="${H - m.b - Y(h.density[i])}" fill="${C.light}"><title>${nf(h.edges[i], 3)}–${nf(h.edges[i + 1], 3)} cm: ${nf(100 * c / mc.M, 2)}% hasil</title></rect>`; });
  g += `<line x1="${X(L0)}" x2="${X(L0)}" y1="${m.t}" y2="${H - m.b}" stroke="${C.blue}" stroke-width="2"/>`;
  for (const v of [L0 - wc, L0 + wc]) g += `<line x1="${X(v)}" x2="${X(v)}" y1="${m.t}" y2="${H - m.b}" stroke="${C.red}" stroke-width="1.6" stroke-dasharray="6 4"/>`;
  for (const t of ticks(xmin, xmax, 6)) g += `<text x="${X(t)}" y="${H - m.b + 17}" font-size="11" text-anchor="middle">${nf(t, 3)}</text>`;
  g += `<text x="${(m.l + W - m.r) / 2}" y="${H - 6}" font-size="12" text-anchor="middle">Panjang buku L (cm)</text><text transform="translate(16 ${H / 2}) rotate(-90)" font-size="12" text-anchor="middle">Kerapatan probabilitas</text>`;
  g += `<g font-size="11.5"><line x1="${m.l + 6}" x2="${m.l + 26}" y1="14" y2="14" stroke="${C.blue}" stroke-width="2"/><text x="${m.l + 31}" y="18">nilai hitung</text>
    <rect x="${m.l + 120}" y="8" width="18" height="11" fill="${C.green}" opacity=".3"/><text x="${m.l + 143}" y="18">interval 95%</text>
    <line x1="${m.l + 240}" x2="${m.l + 260}" y1="14" y2="14" stroke="${C.red}" stroke-width="1.6" stroke-dasharray="5 3"/><text x="${m.l + 265}" y="18">batas maksimum ±Δ</text></g>`;
  return g + '</svg>';
}
function svgLines(rows, P) {
  const W = 720, H = 300, m = { l: 70, r: 18, t: 30, b: 44 };
  const xs = rows.map(r => r.s), all = rows.flatMap(r => [r.dL_n, r.dL_nref]), ymin = Math.min(0, ...all) * 1.15, ymax = Math.max(0, ...all) * 1.15 || 1;
  const X = v => m.l + (W - m.l - m.r) * (v - Math.min(...xs)) / (Math.max(...xs) - Math.min(...xs)), Y = v => H - m.b - (H - m.t - m.b) * (v - ymin) / (ymax - ymin);
  let g = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Pengaruh pergeseran piksel terhadap panjang buku">`;
  for (const t of ticks(ymin, ymax, 4)) g += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(t)}" y2="${Y(t)}" stroke="#e3e8f0"/><text x="${m.l - 6}" y="${Y(t) + 4}" font-size="11" text-anchor="end">${nf(t, 3)}</text>`;
  g += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(0)}" y2="${Y(0)}" stroke="#7a8697"/>`;
  const line = (key, color) => { g += `<polyline fill="none" stroke="${color}" stroke-width="2.4" points="${rows.map(r => X(r.s) + ',' + Y(r[key])).join(' ')}"/>` + rows.map(r => `<circle cx="${X(r.s)}" cy="${Y(r[key])}" r="4" fill="${color}"><title>${r.s > 0 ? '+' : ''}${r.s} px: ΔL = ${nf(r[key], 4)} cm</title></circle>`).join(''); };
  line('dL_n', C.blue); line('dL_nref', C.red);
  rows.forEach(r => g += `<text x="${X(r.s)}" y="${H - m.b + 17}" font-size="11" text-anchor="middle">${r.s > 0 ? '+' : ''}${r.s}</text>`);
  g += `<text x="${(m.l + W - m.r) / 2}" y="${H - 6}" font-size="12" text-anchor="middle">Pergeseran penentuan tepi (piksel)</text><text transform="translate(16 ${H / 2}) rotate(-90)" font-size="12" text-anchor="middle">ΔL (cm)</text>
    <g font-size="12"><line x1="${m.l + 8}" x2="${m.l + 30}" y1="14" y2="14" stroke="${C.blue}" stroke-width="2.4"/><text x="${m.l + 36}" y="18">bila n bergeser</text><line x1="${m.l + 170}" x2="${m.l + 192}" y1="14" y2="14" stroke="${C.red}" stroke-width="2.4"/><text x="${m.l + 198}" y="18">bila n_ref bergeser</text></g>`;
  return g + '</svg>';
}
function svgIntervals(rows, ref, label) {
  const W = 760, rowH = 44, H = rows.length * rowH + 54, L = 230, R = 120, w = W - L - R;
  const lo = Math.min(...rows.map(r => r.lo)), hi = Math.max(...rows.map(r => r.hi)), pad = (hi - lo) * 0.08 || 0.01, a = lo - pad, b = hi + pad;
  const X = v => L + w * (v - a) / (b - a);
  let g = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">`;
  for (const t of ticks(a, b, 5)) g += `<line x1="${X(t)}" x2="${X(t)}" y1="8" y2="${H - 34}" stroke="#e3e8f0"/><text x="${X(t)}" y="${H - 16}" font-size="11" text-anchor="middle">${nf(t, 3)}</text>`;
  g += `<line x1="${X(ref)}" x2="${X(ref)}" y1="8" y2="${H - 34}" stroke="${C.blue}" stroke-width="1.6" stroke-dasharray="4 3"/>`;
  rows.forEach((r, i) => { const y = 24 + i * rowH;
    g += `<text x="${L - 10}" y="${y + 4}" font-size="13" text-anchor="end">${esc(r.label)}</text><line x1="${X(r.lo)}" x2="${X(r.hi)}" y1="${y}" y2="${y}" stroke="${r.color}" stroke-width="5" stroke-linecap="round"><title>${esc(r.label)}: ${nf(r.lo, 4)} – ${nf(r.hi, 4)} cm</title></line>
      <line x1="${X(r.lo)}" x2="${X(r.lo)}" y1="${y - 9}" y2="${y + 9}" stroke="${r.color}" stroke-width="2"/><line x1="${X(r.hi)}" x2="${X(r.hi)}" y1="${y - 9}" y2="${y + 9}" stroke="${r.color}" stroke-width="2"/>
      <circle cx="${X(r.mid)}" cy="${y}" r="4.5" fill="#fff" stroke="${r.color}" stroke-width="2"/><text x="${X(r.hi) + 10}" y="${y + 4}" font-size="12" font-weight="700">±${nf((r.hi - r.lo) / 2, 3)}</text>`; });
  return g + `<text x="${L + w / 2}" y="${H - 2}" font-size="12" text-anchor="middle">Panjang buku (cm)</text></svg>`;
}

// ---------------------------------------------------------------- tab: ringkasan
function renderRingkasan() {
  const P = S.paket, h = P.hasil, st = P.status, p = P.params;
  const kst = (st.L_ref === 'aktual' && st.n_ref === 'aktual') ? 'aktual' : (st.n_ref === 'sintetis' ? 'sintetis' : 'pengguna');
  const kpi = (t, v, u, b, cls = '') => `<div class="kpi ${cls}"><div class="t">${t}</div><div class="v">${v} <span class="u">${u}</span></div>${b}</div>`;
  let h2 = '<div class="grid g4">' + kpi('Panjang penggaris pada citra n_ref', nf(p.n_ref, 0), 'px', badge(st.n_ref)) + kpi('Panjang buku pada citra n', nf(p.n, 0), 'px', badge(st.n))
    + kpi('Faktor konversi k = L_ref / n_ref', nf(h.k, 6), 'cm/px', badge(kst)) + kpi('Panjang buku dilaporkan', h.lapor.teks, 'cm', `<span class="note">hitung: ${nf(h.L, 4)} cm</span>`, 'hero') + '</div>';
  h2 += `<div class="card" style="margin-top:14px"><h2>Hasil dan cara penulisannya</h2>
    <p>L = k · n = ${nf(h.k, 6)} cm/px × ${nf(p.n, 0)} px = <strong>${nf(h.L, 4)} cm</strong>. Ketidakpastian ${p.dasar === 'maks' ? 'maksimum' : 'diperluas U (k = 2)'} Δ = ${nf(p.dasar === 'maks' ? h.worst : h.U, 4)} cm
    ditulis dengan satu angka penting (${nf(h.lapor.delta, h.lapor.desimal)} cm), dan nilai dibulatkan ke desimal yang sama, sehingga <strong>L = (${esc(h.lapor.teks)}) cm</strong> (Subbab 2.6.4). Ketidakpastian relatif ≈ ${nf(100 * h.lapor.delta / h.lapor.nilai, 1)}%.</p>
    <p class="note">Rumus: Persamaan 3.1–3.2; perambatan ketidakpastian: Persamaan 2.6–2.7 dan 3.3–3.6.</p></div>`;
  const V = S.verifMC || P.verifikasi;
  h2 += '<div class="card"><h2>Pencocokan dengan angka pada makalah</h2>';
  if (!V) h2 += `<p>Pencocokan hanya berlaku bila L_ref, n_ref, n, NST, dan ketidakpastian tepi sama dengan data makalah. Saat ini parameter telah diubah.</p><button class="btn sec" id="btnBackPaper" type="button">↺ Kembalikan data makalah</button>`;
  else {
    h2 += `<p class="${V.semua_lulus ? 'ok-t' : 'bad-t'}" id="verifSum">${V.semua_lulus ? '✓' : '✗'} ${V.lulus} dari ${V.total} angka dashboard sama dengan angka pada makalah${V.mc_termasuk ? ' (termasuk Monte Carlo)' : ' (Monte Carlo menyusul setelah simulasi selesai)'}.</p>
    <details class="inner"><summary>Lihat rincian pemeriksaan</summary><div class="tw"><table><thead><tr><th>Pemeriksaan</th><th>Dashboard</th><th>Makalah</th><th>Hasil</th></tr></thead><tbody>`
      + V.item.map(x => `<tr><td>${esc(x.label)}</td><td>${esc(x.hitung)}</td><td>${esc(x.makalah)}</td><td class="${x.lulus ? 'ok-t' : 'bad-t'}">${x.lulus ? '✓' : '✗'}</td></tr>`).join('') + '</tbody></table></div></details>';
  }
  h2 += '</div>';
  const rows = S.info.fields.map(f => `<div>${esc(f.label)}</div><div>${esc(Array.isArray(p[f.key]) ? p[f.key].join(', ') : (f.key === 'dasar' ? (p.dasar === 'maks' ? 'batas maksimum' : 'U (k = 2)') : (f.key === 'seed' ? String(p.seed) : nf(p[f.key], Number.isInteger(p[f.key]) ? 0 : 3))))} <span class="unit">${esc(f.unit)}</span></div><div>${badge(st[f.key])}</div>`).join('')
    + `<div>Hasil ukur manual</div><div>${P.manual.status === 'belum_ada_data' ? '—' : nf(P.manual.L_manual, 2) + ' cm'}</div><div>${badge(st.manual)}</div>`;
  h2 += `<div class="card"><h2>Status setiap parameter: data aktual, asumsi, atau skenario</h2><div class="status-list">${rows}</div>
    <p class="note">Data aktual = hasil pengamatan kelompok yang tercantum di makalah. Asumsi = nilai penyusun yang menunggu persetujuan kelompok. Skenario = perhitungan hipotetis, bukan hasil percobaan. Data yang belum tersedia ditandai "Belum diisi" dan tidak dipakai sebagai data aktual.</p></div>`;
  $('#r-ringkasan').innerHTML = h2;
  const b = $('#btnBackPaper'); if (b) b.onclick = resetPaper;
  S.info.fields.filter(f => f.kind === 'list').forEach(f => { $('#o_' + f.key).textContent = 'Dibaca sebagai: ' + p[f.key].map(x => nf(x, Number.isInteger(x) ? 0 : 2)).join('; ') + ' ' + f.unit; });
  $$('#formParams .badge').forEach(el => { const k = el.id.slice(2); el.className = 'badge b-' + st[k]; el.textContent = S.info.status_label[st[k]]; });
}

// ---------------------------------------------------------------- pemeriksaan mutu pemotretan (modul 6, Tabel 4.8)
function renderMutu() {
  const m = S.paket.mutu, ok = m.dikonfirmasi === m.total;
  const bd = $('#mutuBadge'); bd.className = 'badge ' + (ok ? 'b-manual_aktual' : 'b-kosong'); bd.textContent = `${m.dikonfirmasi} dari ${m.total} butir dikonfirmasi`;
  const cls = { rendah: 'ok', sedang: 'warn', tinggi: 'bad' }[m.level];
  $('#mutuRes').innerHTML = `<div class="verdict ${cls}">Galat kedalaman (skenario Z = ${nf(m.Z, 0)} cm, ΔZ = ${nf(m.dZ, 1)} cm): ≈ ${nf(m.rel_pct, 1)}% atau ${nf(m.abs_cm, 2)} cm pada L, yaitu ${nf(m.kali_delta, 1)} × Δ maksimum (${nf(S.paket.hasil.worst, 4)} cm). ${esc(m.saran)}</div>
    ${ok ? '' : '<p class="note">Butir yang belum dicentang dianggap <strong>belum dikonfirmasi</strong>, bukan dianggap terpenuhi.</p>'}`;
}

// ---------------------------------------------------------------- tab: ketidakpastian
function renderUnc() {
  const h = S.paket.hasil, kpi = (t, v, u, n) => `<div class="kpi"><div class="t">${t}</div><div class="v">${v} <span class="u">${u}</span></div><span class="note">${n}</span></div>`;
  let o = '<div class="grid g4">' + kpi('Ketidakpastian maksimum Δ', nf(h.worst, 4), 'cm', 'Persamaan 2.6 (kasus terburuk)') + kpi('Standar gabungan u_c', nf(h.uc, 4), 'cm', 'Persamaan 2.7 (kuadratik)')
    + kpi('Diperluas U (k = 2)', nf(h.U, 3), 'cm', 'cakupan sekitar 95%') + kpi('Ketidakpastian relatif', nf(h.rel_total, 2), '%', 'jumlah komponen, Persamaan 3.3') + '</div>';
  const nm = { L_ref: 'L_ref', n: 'n', n_ref: 'n_ref' };
  o += `<div class="card" style="margin-top:14px"><h2>Anggaran ketidakpastian (Tabel 4.2 pada makalah)</h2><div class="tw"><table><thead><tr><th>Masukan</th><th>Nilai</th><th>Δ maks.</th><th>Koefisien sensitivitas c</th><th>|c|·Δ (cm)</th><th>u standar</th><th>c·u (cm)</th><th>Kontribusi u²</th></tr></thead><tbody>`
    + h.anggaran.map(a => `<tr><td>${nm[a.nama]}</td><td>${nf(a.nilai, a.sat_nilai === 'cm' ? 2 : 0)} ${a.sat_nilai}</td><td>${nf(a.maks, a.sat_maks === 'cm' ? 3 : 2)} ${a.sat_maks}</td><td>${nf(a.c, a.sat_c ? 6 : 5)} ${a.sat_c}</td><td>${nf(a.kontrib_maks, 4)}</td><td>${nf(a.u, 4)} ${a.sat_maks}</td><td>${nf(a.kontrib_u, 4)}</td><td>${nf(a.share, 1)}%</td></tr>`).join('')
    + `<tr><td><strong>Jumlah</strong></td><td></td><td></td><td></td><td><strong>${nf(h.worst, 4)}</strong></td><td></td><td>u_c = <strong>${nf(h.uc, 4)}</strong></td><td><strong>100%</strong></td></tr></tbody></table></div>
    <p class="note">Koefisien: ∂L/∂L_ref = n/n_ref, ∂L/∂n = L_ref/n_ref, ∂L/∂n_ref = −L_ref·n/n_ref² (Persamaan 3.4–3.6). u = a/√3 untuk distribusi persegi panjang; n dan n_ref dibentuk dari selisih dua tepi.</p></div>`;
  o += `<div class="card"><h2>Kontribusi tiap masukan terhadap varians u²(L)</h2>${svgBars(h.anggaran.map((a, i) => ({ label: nm[a.nama] + (a.nama === 'L_ref' ? ' (pembacaan penggaris)' : ''), value: a.share, color: [C.blue, C.light, C.pale][i] })), { label: 'Kontribusi ketidakpastian' })}
    <p>Komponen terbesar: <strong>${esc(nm[[...h.anggaran].sort((x, y) => y.share - x.share)[0].nama])}</strong>. Bila galat tepi pada citra dianggap nol, u_c turun dari ${nf(h.uc, 4)} cm menjadi ${nf(h.uc_tanpa_tepi, 4)} cm (turun ${nf(h.turun_tanpa_tepi_pct, 0)}%).</p></div>`;
  o += `<div class="card"><h2>Uji kelinieran (hampiran orde pertama)</h2><p>∂²L/∂n_ref² = 2·L_ref·n/n_ref³ = ${nf(h.d2 * 1e5, 2)} × 10⁻⁵ cm/px². Suku orde kedua = ½ · ∂²L/∂n_ref² · Δn_ref² = <strong>${nf(h.orde2 * 1e5, 1)} × 10⁻⁵ cm</strong>, atau sekitar ${h.rasio_orde2 ? nf(h.rasio_orde2, 0) : '—'} kali lebih kecil daripada Δ = ${nf(h.worst, 4)} cm. Linearisasi dapat diterima bila rasio ini jauh lebih besar dari 1.</p></div>`;
  $('#r-unc').innerHTML = o;
}

// ---------------------------------------------------------------- tab: sensitivitas dan skenario
function renderSens() {
  const P = S.paket, h = P.hasil, s = n => (n > 0 ? '+' : n < 0 ? '−' : '') + nf(Math.abs(n), 4);
  let o = `<div class="card"><h2>Sensitivitas terhadap pergeseran penentuan tepi (Tabel 4.4)</h2><p class="note">Dihitung langsung dari model L = L_ref·n/n_ref untuk nilai Anda sekarang; bukan hasil percobaan baru.</p>
    <div class="tw"><table><thead><tr><th>Pergeseran</th><th>L bila n berubah (cm)</th><th>ΔL (cm)</th><th>L bila n_ref berubah (cm)</th><th>ΔL (cm)</th></tr></thead><tbody>`
    + P.geser.map(r => `<tr><td>${r.s > 0 ? '+' : '−'}${Math.abs(r.s)} px</td><td>${nf(r.L_n, 4)}</td><td>${s(r.dL_n)}</td><td>${nf(r.L_nref, 4)}</td><td>${s(r.dL_nref)}</td></tr>`).join('') + '</tbody></table></div>'
    + svgLines(P.geser, P) + `<p>Satu piksel setara ${nf(h.mm_per_piksel, 3)} mm; satu mm skala penggaris setara ${nf(h.piksel_per_mm, 2)} piksel. Pergeseran n menaikkan L, sedangkan pergeseran n_ref menurunkannya (tanda koefisien pada Persamaan 3.6).</p></div>`;
  const dz = P.params.dZ_list;
  o += `<div class="card"><h2>Skenario perbedaan kedalaman (Tabel 4.5) ${badge('skenario')}</h2><p class="note">Galat relatif ≈ ΔZ/Z karena k = Z/f (Persamaan 2.13). Ini skenario hipotetis, bukan pengukuran. Warna merah makin pekat bila galat makin besar dibanding Δ maksimum (${nf(h.worst, 4)} cm).</p>
    <div class="tw"><table class="heat"><thead><tr><th>Jarak kamera Z</th>${dz.map(d => `<th>ΔZ = ${nf(d, 1)} cm</th>`).join('')}</tr></thead><tbody>`
    + P.skenario.map(r => `<tr><td>${nf(r.Z, 0)} cm</td>${r.sel.map(c => { const q = c.abs_cm / h.worst, a = Math.min(.72, q / 6 * .72); return `<td style="background:rgba(176,58,46,${a.toFixed(2)})" title="${nf(q, 1)}× Δ maksimum">${nf(c.rel_pct, 1)}% (${nf(c.abs_cm, 2)} cm)</td>`; }).join('')}</tr>`).join('') + '</tbody></table></div></div>';
  o += `<div class="card"><h2>Faktor konversi model kamera ponsel (Tabel 4.6) ${badge('skenario')}</h2><p class="note">k = Z·p/f dengan f = ${nf(P.params.f_mm, 1)} mm dan p = ${nf(P.params.pitch_um, 1)} µm pada resolusi penuh. Ilustrasi, bukan kamera kelompok.</p>
    <div class="tw"><table><thead><tr><th>Jarak Z</th><th>k (mm/piksel)</th><th>Panjang L tampak (piksel)</th></tr></thead><tbody>` + P.skala.map(r => `<tr><td>${nf(r.Z, 0)} cm</td><td>${nf(r.k_mm, 3)}</td><td>${nf(r.px_L, 0)}</td></tr>`).join('') + `</tbody></table></div>
    <p>Pada data makalah panjang buku tampak ${nf(P.params.n, 0)} piksel (k = ${nf(h.mm_per_piksel, 3)} mm/piksel).</p></div>`;
  $('#r-sens').innerHTML = o;
}

// ---------------------------------------------------------------- tab: Monte Carlo
function renderMC() {
  const el = $('#mcRes'); if (!S.paket) return; const P = S.paket, mc = S.mc;
  const busy = S.mcBusy ? `<p><span class="spin"></span>Menjalankan ${nf(P.params.M, 0)} percobaan…</p>` : '';
  if (!mc) { el.innerHTML = busy || '<p class="note">Belum ada hasil simulasi.</p>'; return; }
  const kpi = (t, v, u) => `<div class="kpi"><div class="t">${t}</div><div class="v">${v} <span class="u">${u}</span></div></div>`;
  el.innerHTML = busy + '<div class="grid g4">' + kpi('Rata-rata', nf(mc.mean, 4), 'cm') + kpi('Simpangan baku', nf(mc.std, 4), 'cm') + kpi('Interval 95%', `${nf(mc.lo, 3)} – ${nf(mc.hi, 3)}`, 'cm')
    + kpi('Rentang ekstrem', `${nf(mc.min, 3)} – ${nf(mc.max, 3)}`, 'cm') + '</div>'
    + `<div class="card" style="margin-top:14px"><h2>Distribusi hasil pengukuran panjang buku (M = ${nf(mc.M, 0)}, seed ${mc.seed})</h2>${svgHist(mc, P)}
    <p>${nf(mc.dalam_worst_pct, 2)}% hasil simulasi berada dalam ±Δ maksimum (${nf(P.hasil.worst, 4)} cm) dan ${nf(mc.dalam_lapor_pct, 2)}% dalam ±${nf(P.hasil.lapor.delta, P.hasil.lapor.desimal)} cm (nilai yang dilaporkan). Penyimpangan ekstrem: −${nf(mc.dev_min, 3)} dan +${nf(mc.dev_max, 3)} cm dari nilai hitung.</p>
    <p class="note">Model: L = L_ref·n/n_ref; L_ref ~ persegi panjang (±${nf(P.hasil.dLref, 3)} cm); tiap tepi ~ persegi panjang (±${nf(P.params.edge_px, 2)} px), n dan n_ref dibentuk dari selisih dua tepi. Ini simulasi atas asumsi ketidakpastian, bukan pengukuran berulang.</p></div>`;
}

// ---------------------------------------------------------------- tab: kalkulus vs Monte Carlo
function renderCmp() {
  const el = $('#r-cmp'); const P = S.paket; if (!P) return;
  if (!S.mc) { el.innerHTML = `<div class="card"><h2>Kalkulus vs Monte Carlo</h2><p>${S.mcBusy ? '<span class="spin"></span>Menjalankan simulasi…' : 'Hasil simulasi belum tersedia.'}</p></div>`; return; }
  const h = P.hasil, mc = S.mc, pb = S.perb;
  let o = `<div class="card"><h2>Perbandingan metode kalkulus (diferensial total) dan Monte Carlo (Tabel 4.3)</h2><div class="tw"><table><thead><tr><th>Besaran</th><th>Kalkulus (cm)</th><th>Monte Carlo (cm)</th><th>Selisih</th></tr></thead><tbody>`
    + pb.baris.map(b => `<tr><td>${esc(b.nama)}<br><span class="note">${esc(b.ket)}</span></td><td>${nf(b.kalkulus, 4)}</td><td>${nf(b.mc, 4)}</td><td>${b.selisih_pct === null ? '—' : (b.selisih_pct > 0 ? '+' : '') + nf(b.selisih_pct, 2) + '%'}</td></tr>`).join('') + '</tbody></table></div>';
  o += `<div class="verdict ${pb.std_cocok ? 'ok' : 'warn'}">${pb.std_cocok ? '✓ ' : '! '}${esc(pb.kesimpulan)}</div></div>`;
  const rows = [
    { label: 'Kasus terburuk (±Δ)', lo: h.L - h.worst, hi: h.L + h.worst, mid: h.L, color: C.red }, { label: 'Standar gabungan (±u_c)', lo: h.L - h.uc, hi: h.L + h.uc, mid: h.L, color: C.blue },
    { label: 'Diperluas (±U, k = 2)', lo: h.L - h.U, hi: h.L + h.U, mid: h.L, color: C.blue }, { label: 'Monte Carlo 95% (P2,5–P97,5)', lo: mc.lo, hi: mc.hi, mid: mc.mean, color: C.green },
    { label: 'Monte Carlo rentang ekstrem', lo: mc.min, hi: mc.max, mid: mc.mean, color: C.green }];
  o += `<div class="card"><h2>Interval ketidakpastian menurut tiap metode</h2>${svgIntervals(rows, h.L, 'Perbandingan interval ketidakpastian kalkulus dan Monte Carlo')}<p class="note">Garis putus-putus = nilai hitung L = ${nf(h.L, 4)} cm. Titik = pusat interval.</p></div>`;
  el.innerHTML = o;
}

// ---------------------------------------------------------------- tab: pembandingan manual
function renderMan() {
  const P = S.paket, m = P.manual, el = $('#manRes'); if (!P) return;
  $('#m_badge').className = 'badge b-' + P.status.manual; $('#m_badge').textContent = S.info.status_label[P.status.manual];
  if (m.status === 'belum_ada_data') { el.innerHTML = `<div class="verdict warn">Belum ada data ukur manual. Isi hasil ukur panjang buku dengan penggaris pada kolom di atas. Selama kosong, pembandingan tidak dihitung dan tidak dianggap sebagai data aktual.</div>`; return; }
  const ok = m.status === 'konsisten';
  const rows = [{ label: 'Computer vision (dilaporkan)', lo: m.L_cv - m.d_cv, hi: m.L_cv + m.d_cv, mid: m.L_cv, color: C.blue }, { label: 'Pembacaan manual (foto)', lo: m.L_manual - m.U_manual, hi: m.L_manual + m.U_manual, mid: m.L_manual, color: C.green }];
  el.innerHTML = `<div class="tw"><table><thead><tr><th>Metode</th><th>Panjang buku (cm)</th><th>Ketidakpastian (cm)</th></tr></thead><tbody><tr><td>Computer vision (kamera dan OpenCV)</td><td>${nf(m.L_cv, P.hasil.lapor.desimal)}</td><td>${nf(m.d_cv, P.hasil.lapor.desimal)}</td></tr>
    <tr><td>Pembacaan manual pada foto</td><td>${nf(m.L_manual, 2)}</td><td>${nf(m.U_manual, 2)}</td></tr><tr><td>Selisih |ΔL|</td><td>${nf(m.selisih, 3)}</td><td>—</td></tr><tr><td>Batas konsistensi U₁ + U₂</td><td>${nf(m.batas, 3)}</td><td>—</td></tr></tbody></table></div>
    <div class="verdict ${ok ? 'ok' : 'bad'}">${ok ? '✓ Konsisten' : '✗ Belum konsisten'}: selisih ${nf(m.selisih, 3)} cm ${ok ? '≤' : '>'} ${nf(m.batas, 3)} cm (Persamaan 2.9).</div>
    ${svgIntervals(rows, m.L_cv, 'Perbandingan hasil computer vision dan ukur manual')}<p class="note">Selisih memakai nilai yang dilaporkan (dibulatkan), seperti Tabel 4.7 makalah; tanpa pembulatan: ${nf(m.selisih_tak_dibulatkan, 4)} cm.
    ${m.aktual ? '' : 'Nilai manual ini belum dinyatakan sebagai data aktual kelompok.'}</p>`;
}

// ---------------------------------------------------------------- tab: foto dan deteksi
async function kirimFoto(fd) {
  const el = $('#fotoRes'); el.innerHTML = '<p><span class="spin"></span>Mendeteksi penggaris dan buku (GrabCut dapat memerlukan beberapa detik)…</p>';
  let r, d; try { r = await fetch('/api/deteksi', { method: 'POST', body: fd }); d = await r.json(); } catch (e) { el.innerHTML = '<div class="verdict bad">Gagal menghubungi server.</div>'; return; }
  if (!d.ok) { el.innerHTML = `<div class="verdict bad">${esc(Object.values(d.errors || {}).join('; '))}</div>`; return; }
  S.foto = d;
  el.innerHTML = `<div class="grid g2"><div><img class="preview" alt="Hasil deteksi: hijau skala penggaris, merah panjang buku" src="${d.gambar}"></div><div>
    <div class="kpi"><div class="t">Penggaris terdeteksi</div><div class="v">${nf(d.n_ref, 0)} <span class="u">px</span></div></div><div class="kpi" style="margin-top:10px"><div class="t">Buku terdeteksi</div><div class="v">${nf(d.n, 0)} <span class="u">px</span></div></div>
    <p class="note">Citra ${d.lebar} × ${d.tinggi} px. Hijau = skala penggaris 0–20 cm, merah = panjang buku. Hanya jumlah piksel yang diambil; faktor konversi dan panjang dihitung ulang dari L_ref pada panel parameter.</p>
    ${d.sintetis ? `<p>${badge('sintetis')} Ini citra sintetis bawaan untuk demonstrasi, <strong>bukan data aktual</strong>.</p>` : `<p>${badge('deteksi')} Hasil deteksi dari foto (foto percobaan kelompok atau foto yang Anda unggah).</p>`}
    <button class="btn" id="btnPakai" type="button">Gunakan sebagai n_ref dan n</button></div></div>`;
  $('#btnPakai').onclick = () => { setFields({ n_ref: d.n_ref, n: d.n }); S.sumber = { n_ref: d.sintetis ? 'sintetis' : 'deteksi', n: d.sintetis ? 'sintetis' : 'deteksi' }; toast('Nilai piksel dari deteksi dipakai pada parameter.'); refresh(); };
}

// ---------------------------------------------------------------- ekspor
async function unduh(fmt) {
  const r = await fetch('/api/ekspor/' + fmt, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload()) });
  if (!r.ok) { let m = 'Ekspor gagal'; try { m += ': ' + Object.values((await r.json()).errors).join('; '); } catch (e) { } toast(m); return; }
  const blob = await r.blob(), a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'hasil_pengukuran.' + fmt; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000); toast(`Berkas hasil_pengukuran.${fmt} diunduh.`);
}

// ---------------------------------------------------------------- kerangka tab
function buildPanels() {
  $('#tabs').innerHTML = TABS.map(([id, t], i) => `<button class="tab" role="tab" id="t-${id}" aria-controls="p-${id}" aria-selected="${i === 0}" tabindex="${i === 0 ? 0 : -1}" type="button">${t}</button>`).join('');
  $('#panels').innerHTML = TABS.map(([id]) => `<section class="tabpanel" role="tabpanel" id="p-${id}" aria-labelledby="t-${id}" ${id === 'ringkasan' ? '' : 'hidden'}></section>`).join('');
  $('#p-ringkasan').innerHTML = `<div id="r-ringkasan"></div><div class="card" id="mutuCard"><h2>Pemeriksaan mutu pemotretan <span class="badge b-kosong" id="mutuBadge"></span></h2>
    <p class="note">Centang hanya bila butir benar-benar terpenuhi saat pemotretan. Z dan ΔZ di bawah adalah skenario hipotetis (bukan hasil pengukuran).</p>
    <div class="status-list" style="grid-template-columns:1fr">${['kamera|Kamera diposisikan tegak lurus bidang objek', 'bidang|Penggaris sebidang dengan permukaan atas buku', 'cahaya|Pencahayaan merata, tanpa bayangan dan pantulan', 'catat|Resolusi citra dan jarak pemotretan dicatat'].map(s => { const [k, l] = s.split('|'); return `<label><input type="checkbox" class="u_cek" data-k="${k}" style="width:auto"> ${l}</label>`; }).join('')}</div>
    <div class="row"><div class="field"><label for="u_Z">Jarak kamera Z <span class="unit">cm</span> <span class="badge b-skenario">Skenario simulasi</span></label><input id="u_Z" type="number" step="any" value="20"><small class="err" id="e_u_Z"></small></div>
    <div class="field"><label for="u_dZ">Selisih ketinggian ΔZ <span class="unit">cm</span> <span class="badge b-skenario">Skenario simulasi</span></label><input id="u_dZ" type="number" step="any" value="1"><small class="err" id="e_u_dZ"></small></div></div><div id="mutuRes"></div></div>`; $('#p-unc').innerHTML = '<div id="r-unc"></div>'; $('#p-sens').innerHTML = '<div id="r-sens"></div>'; $('#p-cmp').innerHTML = '<div id="r-cmp"></div>';
  $('#p-mc').innerHTML = `<div class="card"><h2>Simulasi Monte Carlo</h2><p>Membangkitkan M nilai acak untuk L_ref, n_ref, dan n lalu menghitung L = L_ref·n/n_ref (Subbab 3.7). Simulasi berjalan otomatis setiap parameter berubah.</p>
    <div class="row"><button class="btn" id="btnMC" type="button">▶ Jalankan ulang</button><button class="btn sec" id="btnSeed" type="button">🎲 Acak seed</button></div></div><div id="mcRes"></div>`;
  $('#p-man').innerHTML = `<div class="card"><h2>Hasil ukur manual (pembanding) <span class="badge" id="m_badge"></span></h2><p class="note">Pembanding pada makalah (Tabel 4.7): panjang buku dibaca secara manual pada foto yang sama dengan memproyeksikan kedua ujung buku ke skala penggaris. Bila Anda mengukur langsung dengan penggaris, isi nilainya di sini (skala terkecil 1 mm). Kolom dibiarkan kosong bila data belum ada.</p>
    <div class="row"><div class="field"><label for="m_L">Panjang buku hasil ukur manual <span class="unit">cm</span></label><input id="m_L" type="number" step="any" inputmode="decimal" placeholder="belum diisi"><small class="err" id="e_m_L"></small></div>
    <div class="field"><label for="m_nst">Skala terkecil / resolusi pembacaan <span class="unit">mm</span></label><input id="m_nst" type="number" step="any" value="1"><small class="err" id="e_m_nst"></small></div></div>
    <label><input type="checkbox" id="m_aktual" style="width:auto"> Nilai ini adalah hasil pengukuran aktual kelompok</label></div><div class="card"><h2>Hasil pembandingan (Persamaan 2.9)</h2><div id="manRes"></div></div>`;
  $('#p-foto').innerHTML = `<div class="card"><h2>Deteksi dari foto (OpenCV)</h2><p>Unggah foto buku dan penggaris (PNG/JPG, maks. 10 MB). Program <code>ukur_buku.py</code> pada Lampiran A makalah mendeteksi penggaris dan buku, lalu jumlah pikselnya dapat dipakai pada parameter.</p>
    <div class="drop" id="drop"><p>Seret foto ke sini atau</p><label class="btn sec" for="fileIn" style="display:inline-block">Pilih foto</label><input id="fileIn" type="file" accept="image/png,image/jpeg,image/bmp,image/webp" style="display:none"><p class="note">Penggaris harus lebih panjang-ramping daripada buku dan keduanya lebih terang daripada alas.</p></div>
    <div class="row"><button class="btn" id="btnFoto" type="button">Pakai foto percobaan kelompok</button><button class="btn sec" id="btnContoh" type="button">Pakai citra contoh (sintetis)</button></div></div><div class="card"><h2>Hasil deteksi</h2><div id="fotoRes"><p class="note">Belum ada citra yang diproses.</p></div></div>`;
  $('#p-ekspor').innerHTML = `<div class="card"><h2>Ekspor hasil pengukuran</h2><p>Berkas memuat parameter beserta statusnya (aktual / asumsi / skenario / input pengguna), hasil, anggaran ketidakpastian, sensitivitas, skenario, ringkasan Monte Carlo, perbandingan kalkulus–Monte Carlo, pembandingan manual, dan pencocokan dengan makalah.</p>
    <div class="row"><button class="btn" id="exXLSX" type="button">⬇ Excel (.xlsx)</button><button class="btn sec" id="exCSV" type="button">⬇ CSV</button><button class="btn sec" id="exJSON" type="button">⬇ JSON</button></div>
    <p class="note">XLSX cocok dibuka di Excel (sheet terpisah, status data diberi warna). CSV memakai pemisah koma dan titik desimal untuk analisis lanjutan. Ekspor menjalankan ulang simulasi dengan parameter yang sedang ditampilkan.</p></div>`;
  $$('.tab').forEach(b => { b.onclick = () => selectTab(b.id.slice(2)); b.onkeydown = e => { const i = TABS.findIndex(t => t[0] === b.id.slice(2)); const j = e.key === 'ArrowRight' ? (i + 1) % TABS.length : e.key === 'ArrowLeft' ? (i + TABS.length - 1) % TABS.length : -1; if (j >= 0) { selectTab(TABS[j][0]); $('#t-' + TABS[j][0]).focus(); } }; });
  $('#btnMC').onclick = runMC; $('#btnSeed').onclick = () => { $('#f_seed').value = Math.floor(Math.random() * 2 ** 31); schedule(); };
  ['m_L', 'm_nst', 'u_Z', 'u_dZ'].forEach(i => $('#' + i).addEventListener('input', schedule)); $$('.u_cek').forEach(c => c.addEventListener('change', schedule)); $('#m_aktual').addEventListener('change', schedule);
  $('#exXLSX').onclick = () => unduh('xlsx'); $('#exCSV').onclick = () => unduh('csv'); $('#exJSON').onclick = () => unduh('json');
  $('#btnContoh').onclick = () => { const fd = new FormData(); fd.append('contoh', '1'); kirimFoto(fd); };
  $('#btnFoto').onclick = () => { const fd = new FormData(); fd.append('contoh', 'foto'); kirimFoto(fd); };
  const fi = $('#fileIn'), dr = $('#drop'); fi.onchange = () => { if (fi.files[0]) { const fd = new FormData(); fd.append('file', fi.files[0]); kirimFoto(fd); } };
  ['dragover', 'dragenter'].forEach(ev => dr.addEventListener(ev, e => { e.preventDefault(); dr.classList.add('over'); })); ['dragleave', 'drop'].forEach(ev => dr.addEventListener(ev, e => { e.preventDefault(); dr.classList.remove('over'); }));
  dr.addEventListener('drop', e => { const f = e.dataTransfer.files[0]; if (f) { const fd = new FormData(); fd.append('file', f); kirimFoto(fd); } });
}
function selectTab(id) {
  S.tab = id; TABS.forEach(([t]) => { const on = t === id; $('#t-' + t).setAttribute('aria-selected', on); $('#t-' + t).tabIndex = on ? 0 : -1; $('#p-' + t).hidden = !on; });
  history.replaceState(null, '', '#' + id);
}
function resetPaper() {
  setFields(S.info.paper); S.sumber = {}; const pm = S.info.paper_manual; $('#m_L').value = pm.L; $('#m_nst').value = pm.nst_mm; $('#m_aktual').checked = pm.aktual; $('#u_Z').value = 20; $('#u_dZ').value = 1; $$('.u_cek').forEach(c => c.checked = false); refresh();
}

// ---------------------------------------------------------------- mulai
async function init() {
  const r = await fetch('/api/info'); S.info = await r.json();
  $('#envInfo').textContent = `v${S.info.versi} · Python ${S.info.lingkungan.python} · NumPy ${S.info.lingkungan.numpy} · OpenCV ${S.info.lingkungan.opencv}`;
  buildForm(); buildPanels();
  { const pm = S.info.paper_manual; $('#m_L').value = pm.L; $('#m_nst').value = pm.nst_mm; $('#m_aktual').checked = pm.aktual; }
  $('#btnReset').onclick = () => { resetPaper(); toast('Parameter dikembalikan ke data makalah.'); };
  $('#btnPresent').onclick = e => { const on = document.body.classList.toggle('present'); e.currentTarget.setAttribute('aria-pressed', on); };
  const mq = window.matchMedia('(min-width:1021px)'); const fit = () => { $('#paramBox').open = mq.matches; }; fit(); mq.addEventListener('change', fit);
  const h = location.hash.slice(1); if (TABS.some(t => t[0] === h)) selectTab(h);
  await refresh();
}
init();
