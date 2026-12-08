// main.js — /*NOM*/ (LSO 9:16, common model in outils/, written by outils/lso_film.py; first made for the LSO of L004, last tuned on L007): every shot is a 3D model of hd2d.js; this file draws the texts, the subtitles,
// the hook (shock line word by word) and the house signature, in the portrait buffer. Engine and text helpers from the episode's long film; the 9:16 code from L003/L004 step 9.
import { W, H, FB, C, LUT, RGB, makeOut, darken, bayer, hash, clamp, T } from './px.js';
import { text as text0, textW, textOutlined as textO0, wrap, LINE_H } from './font.js';
// every text drawn on the 16:9 picture is recorded (outils/soustitres.mjs): a keyword the subtitle box would hide gets moved up (RENDU.md §4, Kev 2026-11-09)
let TXA = [], SUBBOX = null, INSUB = false;
const rec = (f, s, x, y, sc) => { if (f === fb && !INSUB && s.trim()) TXA.push({ s, x0: x, y0: y, x1: x + textW(s, sc), y1: y + 7 * sc }); };
const text = (f, s, x, y, col, sh = null, sc = 1) => { rec(f, s, x, y, sc); return text0(f, s, x, y, col, sh, sc); };
const textOutlined = (f, s, x, y, col, o, sc = 2) => { rec(f, s, x, y, sc); return textO0(f, s, x, y, col, o, sc); };
import { initHD, HD_PLANS } from './hd2d.js';
import { spr, blitS, ell, poly, person, woodBg, paper, target, outline } from './art.js';

const q = new URLSearchParams(location.search);
const NOSUB = q.has('nosub');
const fb = new FB(), canvas = document.getElementById('c'), out = makeOut(canvas);
// 9:16 extracts (?v&ext=E1): 360×640 buffer shown ×3. 3D shots fill the portrait frame; the 16:9 pixel layer (pixel shots, texts) sits in the middle
// with its edges extended to the full height; subtitles are larger, in the lower third. ext.json (09-export/extraits.py): hook, segments of the long film, end line.
// carousel slides (?v&car): car.json (09-export/carrousel/carrousel.sh) = one frame of the film per slide + its texts; render(i) draws slide i
const CAR = q.has('car') ? await (await fetch('./car.json')).json() : null;
const V = q.has('v'), EXT = V && !CAR ? (await (await fetch('./ext.json')).json())[q.get('ext')] : null;
const pfb = V ? new FB(360, 640) : null, pout = V ? (canvas.width = 1080, canvas.height = 1920, makeOut(canvas, 360, 640, 3)) : null;
const DEC = await (await fetch('./decoupage.json')).json();
const LANG_EN = globalThis.__LANG_EN = DEC.langue === 'en';   // the EN shorts say langue: 'en' in their decoupage.json (the brand and the set texts follow it)
const SUB = await (await fetch('./subs.json')).json();
const DUR = DEC.duree_finale;
const fin = t => t + DEC.pauses.filter(p => p.a_voix <= t + 1e-6).reduce((a, p) => a + p.duree, 0);
const CUES = SUB.cues.map((c, i, a) => ({ t0: fin(c.t0) - .05, t1: i + 1 < a.length ? fin(a[i + 1].t0) - .05 : DUR - DEC.queue + 2.5, text: c.text }));   // la dernière question s’efface 2,5 s après la voix : écran de fin calme
let nc = 0; DEC.plans.forEach(p => { if (p.plan === 'carte') p.plan = 'c' + ++nc; });   // the 4 chapter cards: c1…c4
const PL = Object.fromEntries(DEC.plans.map(p => [p.plan, p]));
const E = (n, k) => PL[n].evenements[k].t;   // time of the k-th timed event of shot n
const lerp = (a, b, k) => a + (b - a) * k;
const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1);

let TX = [], look = null, after = null, VM = null;   // VM: 9:16 mapping of the current frame (landscape x, y → portrait), null in 16:9
// ———————————————— Screen text ————————————————
const vbox = (x, y, w, h, fill = C.uw, border = C.uk) => { pfb.rect(x + 1, y, w - 2, h, border); pfb.rect(x, y + 1, w, h - 2, border); pfb.rect(x + 1, y + 1, w - 2, h - 2, fill); };
const box = (x, y, w, h, fill = C.uw, border = C.uk) => { fb.rect(x + 1, y, w - 2, h, border); fb.rect(x, y + 1, w, h - 2, border); fb.rect(x + 1, y + 1, w - 2, h - 2, fill); };
const reg = (id, s, x0, y0, x1, y1) => TX.push({ id, text: s, x0: x0 * 6, y0: y0 * 6, x1: x1 * 6, y1: y1 * 6 });
// keyword: centred outlined text in the top band
function kw(id, s, { y = 12, col = C.uw, sc = 2 } = {}) {
  if (VM) { let v = Math.min(sc * 2, Math.max(2, Math.floor(324 / textW(s.split(' ').reduce((a, b) => a.length > b.length ? a : b), 1)))), ls = wrap(s, 324 / v);
    while (VM.top && v > 2 && VM.top - 10 - ls.length * (LINE_H + 2) * v < 8) { v--; ls = wrap(s, 324 / v); }   // shrink until it fits above the picture: « ARTISTE TORTURÉ… » lost its first line off the top
    const Y0 = VM.top ? Math.max(8, VM.top - 10 - ls.length * (LINE_H + 2) * v) : VM.kwY ?? VM.Y(y);   // pixel shots: keywords go above the picture, never on it
    ls.forEach((l, i) => textOutlined(pfb, l, Math.round((360 - textW(l, v)) / 2), Y0 + i * (LINE_H + 2) * v, col, C.uk, v)); return; }
  const lines = wrap(s, 300 / sc);
  lines.forEach((l, i) => textOutlined(fb, l, Math.round((W - textW(l, sc)) / 2), y + i * (LINE_H + 2) * sc, col, C.uk, sc));
  const w = Math.max(...lines.map(l => textW(l, sc))), h = lines.length * (LINE_H + 2) * sc; reg(id, s, (W - w) / 2 - 2, y - 2, (W + w) / 2 + 2, y + h);
}
// stamp: double frame, pops in with a 2-px shake
function stamp(id, s, cx, cy, t0, t, col = C.cer, sc = 2) {
  if (VM) { const k = t - t0, sh = k < .15 ? (k < .07 ? 3 : -2) : 0, v = Math.min(sc * 2, Math.floor(320 / textW(s, 1))), w = textW(s, v) + 14, h = 7 * v + 14;
    const x = Math.max(6, Math.min(354 - w, Math.round(VM.X(cx) - w / 2))) + sh, y = (VM.bottom ? VM.bottom - h - 10 : Math.round(VM.Y(cy) - h / 2)) - sh;   // pixel shots: the stamp sits low, off the text
    vbox(x - 3, y - 3, w + 6, h + 6, col, C.uk); vbox(x, y, w, h, C.uw, col); text(pfb, s, x + 7, y + 7, col, null, v); return; }
  const k = t - t0, sh = k < .15 ? (k < .07 ? 2 : -1) : 0;
  const w = textW(s, sc) + 10, h = 7 * sc + 10, x = Math.round(cx - w / 2) + sh, y = Math.round(cy - h / 2) - sh;
  box(x - 2, y - 2, w + 4, h + 4, col, C.uk); box(x, y, w, h, C.uw, col); text(fb, s, x + 5, y + 5, col, null, sc); reg(id, s, x, y, x + w, y + h);
}
// name label, lower left
function label(id, s, { x = 14, y = 124, col = C.uw, bg = C.uk } = {}) {
  if (VM) { const ls = wrap(s, 164), w = Math.max(...ls.map(l => textW(l, 2))) + 16, X = Math.max(8, Math.min(352 - w, VM.X(x)));   // too wide for 9:16: two lines, same size
    vbox(X, VM.Y(y), w, 8 + 18 * ls.length, bg, col); ls.forEach((l, i) => text(pfb, l, X + 8, VM.Y(y) + 6 + 18 * i, col, null, 2)); return; } const w = textW(s) + 10; box(x, y, w, 15, bg, col); text(fb, s, x + 5, y + 4, col); reg(id, s, x, y, x + w, y + 15); }
// quote on a paper card, upper middle
function quote(id, s, y = 30) {
  if (VM) { const ls = wrap(s, 150), w = Math.max(...ls.map(l => textW(l, 2))) + 24, h = ls.length * LINE_H * 2 + 20, x = Math.round((360 - w) / 2), Y = VM.Y(y);
    vbox(x + 4, Y + 4, w, h, C.uk, C.uk); vbox(x, Y, w, h, C.sand, C.uk); ls.forEach((l, i) => text(pfb, l, x + 12, Y + 10 + i * LINE_H * 2, C.ink, null, 2)); return; }
  const lines = wrap(s, 250), w = Math.max(...lines.map(l => textW(l))) + 20, h = lines.length * LINE_H + 14, x = Math.round((W - w) / 2);
  box(x + 3, y + 3, w, h, C.uk, C.uk); box(x, y, w, h, C.sand, C.uk); lines.forEach((l, i) => text(fb, l, x + 10, y + 8 + i * LINE_H, C.ink)); reg(id, s, x, y, x + w, y + h);
}
// ———————————————— Pixel shots ————————————————
const S = {};
function subtitle(t) {
  const c = CUES.find(c => t >= c.t0 && t < c.t1); if (!c) return;
  const lines = wrap(c.text, 290), w = Math.max(...lines.map(l => textW(l))) + 12, h = lines.length * LINE_H + 8;
  const x = Math.round((W - w) / 2), y = 172 - h; SUBBOX = { x0: x, y0: y, x1: x + w, y1: y + h, s: c.text }; INSUB = true;
  box(x, y, w, h); lines.forEach((l, i) => text(fb, l, Math.round((W - textW(l)) / 2), y + 5 + i * LINE_H, C.uk)); INSUB = false;
}
const OV = [];
const H2 = (a, b = 0, c = 0) => hash(a | 0, b | 0, c | 0);
// ———————————————— Texts: [time, duration, slot, draw] — one text per slot at a time (the newest wins) ————————————————
const ov = (t0, d, slot, f) => OV.push({ t0, d, slot, f });
const at = (n, k) => E(n, k), till = (n, k, d = 2.6) => Math.min(d, PL[n].fin - E(n, k));
const rd = s => Math.max(2.6, [...s].filter(c => !/\s/.test(c)).length / 15 + 1.6);   // reading time (readcheck: 15 letters/s + 1.5 s), never less than 2.6 s
const K = (n, k, id, s, o = {}) => ov(at(n, k), o.d ?? till(n, k, o.d0 ?? rd(s)), o.slot ?? 'top', () => kw(id, s, o));
const Lb = (n, k, id, s, o = {}) => ov(at(n, k), o.d ?? till(n, k, rd(s)), o.slot ?? 'label', () => label(id, s, o));
const St = (n, k, id, s, x, y, col) => ov(at(n, k), till(n, k, Math.max(3, rd(s))), 'stamp', t => stamp(id, s, x, y, at(n, k), t, col));
// a counter that runs from a to b over dur seconds, in big outlined digits (the number is the picture, RENDU.md §4)
const Cnt = (n, k, id, a, b, unit, o = {}) => (ov(at(n, k), o.d ?? till(n, k, 3), o.slot ?? 'top', t => { const v = Math.round(lerp(a, b, seg(t, at(n, k), at(n, k) + (o.dur ?? 1.2)))); kw(id, String(v).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + unit, { sc: o.sc ?? 3, col: o.col ?? C.cor, y: o.y ?? 12 }); }), OV[OV.length - 1].fixed = true);
/*TEXTES*/
// reading time (readcheck, ~1,5 s + 0,067 s per character), pass taken from L001: a short text starts up to 1 s earlier inside its shot, then stays until the next text of its slot
{ const shotOf = t => DEC.plans.find(p => t < p.fin) || DEC.plans[DEC.plans.length - 1];
  for (const o of OV) { if (o.d >= 3.1 || o.fixed) continue;   // a counter starts on its word, never 1 s early (it would show « 0 » over another number)
    const sh = shotOf(o.t0 + .01), early = Math.min(1, o.t0 - sh.debut); o.t0 -= early; o.d += early;
    const next = OV.filter(x => x.slot === o.slot && x.t0 > o.t0 + .05).reduce((m, x) => Math.min(m, x.t0), 1e9), own = shotOf(o.t0 + o.d - .01), nx = DEC.plans[DEC.plans.indexOf(own) + 1],
      stop = o.slot.startsWith('stamp') || o.slot === 'top3' || !nx || nx.plan[0] === 'c' ? own.fin : nx.fin;
    o.d = Math.max(o.d, Math.min(3.1, next - .05 - o.t0, stop - o.t0)); if (o.t0 + o.d > own.fin && o.t0 + o.d - own.fin < .5) o.d = Math.max(own.fin - o.t0, .01); } }   // never a text flashing under 0.5 s on the next shot
// the house signature (last shot): « NAN, SÉRIEUX ?! » in big letters, the ?! in magenta, in the middle of the portrait frame
function sigV(t) { const k = seg(t, at(...SIG), at(...SIG) + .5); if (k <= 0) return; const a = LANG_EN ? 'HOLD UP, REALLY' : 'NAN, SÉRIEUX ', b = '?!', sc = 3, w = textW(a + b, sc), x = Math.round((360 - w) / 2), y = Math.round(250 - (1 - k) * 20);
  textOutlined(pfb, a, x, y, C.uw, C.uk, sc); textOutlined(pfb, b, x + textW(a, sc) + sc, y, C.mag, C.uk, sc); }
const BREATHE = new Set(), breathe = () => {};
function overlays(t) { const best = {}; for (const o of OV) if (t >= o.t0 && t < o.t0 + o.d && (!best[o.slot] || o.t0 >= best[o.slot].t0)) best[o.slot] = o; for (const o of Object.values(best)) o.f(t); }
// —— 9:16 extracts (09-export/extraits.py → ext.json; code taken from the last finished long film's main.js) ——
// pixel shots in 9:16: z 2 = the 16:9 shot at twice its pixel size, a 180 px wide window centred on landscape column cx; z 1 = the whole shot (wide layouts)
const PZ = Object.fromEntries([].map(n => [n, [1]])), IMG = { 2: [110, 360], 1: [200, 180] }, SUB_Y = 486;
function toFilm(t) { let u = t - EXT.hook.d; if (u < 0) return null; for (const [a, b] of EXT.segs) { if (u < b - a) return a + u; u -= b - a; } return null; }
function pasteZ(src, z, cx, y0, opaque) {   // landscape fb → portrait fb, zoom z, landscape column cx at the centre
  const x0 = 180 - cx * z;
  for (let y = 0; y < 180 * z; y++) { const Y = y0 + y; if (Y < 0 || Y >= 640) continue; const sy = (y / z) | 0;
    for (let X = 0; X < 360; X++) { const sx = ((X - x0) / z) | 0; if (sx < 0 || sx >= 320) continue; const c = src.d[sy * 320 + sx]; if (c !== T || opaque) pfb.d[Y * 360 + X] = c === T ? C.uk : c; } } }
function pasteRest(src) {   // overlay drawings that are not kw/stamp/label/quote (gauge, list): their bounding box, at ×2 when it fits
  let x0 = 320, y0 = 180, x1 = -1, y1 = -1;
  for (let y = 0; y < 180; y++) for (let x = 0; x < 320; x++) if (src.d[y * 320 + x] !== T) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 < 0) return; const z = x1 - x0 + 1 <= 170 ? 2 : 1, w = (x1 - x0 + 1) * z, X0 = Math.max(6, Math.min(354 - w, Math.round(VM.X((x0 + x1) / 2) - w / 2))), Y0 = VM.Y(y0);
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const c = src.d[y * 320 + x]; if (c === T) continue; for (let j = 0; j < z; j++) for (let i = 0; i < z; i++) pfb.px(X0 + (x - x0) * z + i, Y0 + (y - y0) * z + j, c); } }
function subV(t, y) {
  const c = CUES.find(c => t >= c.t0 && t < c.t1); if (!c) return;
  const lines = wrap(c.text, 165), w = Math.max(...lines.map(l => textW(l, 2))) + 16, h = lines.length * LINE_H * 2 + 10, x = Math.round((360 - w) / 2);
  vbox(x, y, w, h); lines.forEach((l, i) => text(pfb, l, Math.round((360 - textW(l, 2)) / 2), y + 6 + i * LINE_H * 2, C.uk, null, 2));
}
function hookV(t) {   // the hook (09-export/extraits.py HOOK): a moving 3D scene of the long film, the shock line word by word, the hook voice as a subtitle
  const H_ = EXT.hook, [n, from, at0] = [...H_.scenes].reverse().find(s => t >= s[2]), tf = from + t - at0, sh = PL[n];
  hd.lens(...(H_.zoom?.[n] ?? [])); hd.render(tf, n, tf - sh.debut, sh, E); hd.lens(); hd.canvas.style.visibility = 'visible'; pfb.clear(T);
  const full = [0, 1].map(l => H_.words.filter(w => w[2] === l).map(w => w[0]).join(' ') + (l === 1 ? ' ?!' : '')), last = H_.words[H_.words.length - 1];
  const sc = Math.min(4, ...full.map(f => Math.floor(324 / textW(f, 1))));   // never wider than the frame (« 2 MILLIARDS »)
  full.forEach((f, l) => { const ws = H_.words.filter(w => w[2] === l && t >= w[1]); if (!ws.length) return;
    const x0 = Math.round((360 - textW(f, sc)) / 2), y = 40 + l * (LINE_H + 4) * sc, xe = textOutlined(pfb, ws.map(w => w[0]).join(' '), x0, y, C.uw, C.uk, sc);
    if (l === 1 && t >= last[1]) textOutlined(pfb, '?!', xe + 3 * sc, y, C.mag, C.uk, sc); });
  if (t >= H_.words[0][1]) TX.push({ id: 'choc', text: full.join(' '), x0: 0, y0: 120, x1: 1080, y1: 120 + 88 * 3 });
  if (!NOSUB && t >= .25) { const lines = wrap(H_.text, 165), w = Math.max(...lines.map(l => textW(l, 2))) + 16, h = lines.length * LINE_H * 2 + 10, x = Math.round((360 - w) / 2);
    vbox(x, SUB_Y, w, h); lines.forEach((l, i) => text(pfb, l, Math.round((360 - textW(l, 2)) / 2), SUB_Y + 6 + i * LINE_H * 2, C.uk, null, 2)); }
  pout.present(pfb, LUT.full); pout.show();
}
function renderV(t) {
  if (t < EXT.hook.d && hd) return hookV(t);
  const last = EXT.segs[EXT.segs.length - 1], tf = toFilm(t) ?? last[1] - .001;   // no end card (cut clean): past the last segment, hold its last frame
  const sh = DEC.plans.find(p => tf < p.fin) || DEC.plans[DEC.plans.length - 1];
  if (hd && HD_PLANS.has(sh.plan) && sh.type !== 'P') {   /* a shot typed P in plans.py is drawn in pixel even if a 3D one exists (80 % rule, 2026-12-07) */ hd.render(tf, sh.plan, tf - sh.debut, sh, E); hd.canvas.style.visibility = 'visible'; pfb.clear(T); VM = { X: x => Math.round(x * 1.125), Y: y => Math.round(30 + y * 1.6) }; }
  else { if (hd) hd.canvas.style.visibility = 'hidden'; const [z, cx = 160] = PZ[sh.plan] || [2], [y0, ih] = IMG[z];
    fb.clear(C.uk); S[sh.plan](tf - sh.debut, tf, sh); if (BREATHE.has(sh.plan)) breathe(tf); pfb.clear(C.uk); pasteZ(fb, z, cx, y0, true);
    VM = { X: x => Math.round(180 + (x - cx) * z), Y: y => Math.round(y0 + y * z), top: y0, bottom: y0 + ih }; }
  fb.clear(T); overlays(tf); pasteRest(fb);
  if (!NOSUB) subV(tf, SUB_Y); VM = null;
  pout.present(pfb, LUT.full); pout.show();
}

const hd = initHD(document.getElementById('stage'));
if (hd.prep) for (const p of DEC.plans) if (HD_PLANS.has(String(p.plan)) && p.type !== 'P') await hd.prep(String(p.plan), p, E);   // sets with a physical sky (hd/ciel.js) are prepared once before any render
window.DUR = EXT.dur; window.EV = [];
window.TEXTS = t => { window.render(t); return TX; };
window.SUBTX = t => { window.render(t); return { tx: TXA, sub: SUBBOX }; };
window.render = t => { TX = []; TXA = []; SUBBOX = null; look = null; after = null; renderV(t); const tf = toFilm(t); if (tf !== null && tf >= at(...SIG)) { sigV(tf); pout.present(pfb, LUT.full); pout.show(); } };
window.READY = true;
