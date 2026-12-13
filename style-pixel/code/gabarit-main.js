// main.js — le réalisateur du film (gabarit commun : nan_serieux/style-pixel/code/gabarit-main.js, posé par outils/nouvel_episode.py).
// 16:9 : les plans de 04-decoupage/decoupage.json, mots-clés, tampons, étiquettes, cartes de chapitre, sous-titres, mises en lumière. Les plans
// pixel se dessinent ici ; les plans 3D (H) viennent de hd2d.js, les textes pixel par-dessus. ?n=<aperçu> = un aperçu de décor (hd2d.js).
// 9:16 (?v&ext=E1) : extraits (ext.json, outils/extraits.py) ; (?v&car) : carrousel ; ?thumb : la miniature.
// Le commun est en haut et en bas ; tout ce qui est propre au sujet est entre « PROPRE AU SUJET » et « FIN DU SUJET » : y écrire les plans pixel
// (S['n']), les textes (KW, LB, ST, OVR), les cartes de chapitre (CH), la miniature (THUMB, thumb), les plans qui respirent (BREATHE).
import { W, H, FB, C, LUT, RGB, makeOut, darken, bayer, hash, clamp, T, eio } from './px.js';
import { text as text0, textW, textOutlined as textO0, wrap, LINE_H } from './font.js';
// every text drawn on the 16:9 picture is recorded (outils/soustitres.mjs): a keyword the subtitle box would hide gets moved up (RENDU.md §4, Kev 2026-11-09)
let TXA = [], SUBBOX = null, INSUB = false;
const rec = (f, s, x, y, sc) => { if (f === fb && !INSUB && s.trim()) TXA.push({ s, x0: x, y0: y, x1: x + textW(s, sc), y1: y + 7 * sc }); };
const text = (f, s, x, y, col, sh = null, sc = 1) => { rec(f, s, x, y, sc); return text0(f, s, x, y, col, sh, sc); };
const textOutlined = (f, s, x, y, col, o, sc = 2) => { rec(f, s, x, y, sc); return textO0(f, s, x, y, col, o, sc); };
import { initHD, HD_PLANS } from './hd2d.js';
import { spr, blitS, ell, poly, zoomFB, person, woodBg, paper } from './art.js';   // + les dessins du sujet (art.js)
import { skyP, cloudP, hillsP, grassP, sandP, seaP, palmP, treeP, facadeP, fireP, shadowP } from './kit.js';   // décors pixel riches (loi du détail, STYLE.md §4)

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
const SUB = await (await fetch('./subs.json')).json();
const DUR = DEC.duree_finale;
const fin = t => t + DEC.pauses.filter(p => p.a_voix <= t + 1e-6).reduce((a, p) => a + p.duree, 0);
const CUES = SUB.cues.map((c, i, a) => ({ t0: fin(c.t0) - .05, t1: i + 1 < a.length ? fin(a[i + 1].t0) - .05 : DUR - DEC.queue + 2.5, text: c.text }));   // la dernière question s'efface 2,5 s après la voix : écran de fin calme
let nc = 0; DEC.plans.forEach(p => { p.plan = p.plan === 'carte' ? 'c' + ++nc : String(p.plan); });   // the chapter cards: c1, c2…
const PL = Object.fromEntries(DEC.plans.map(p => [p.plan, p]));
const E = (n, k) => PL[n].evenements[k].t;   // time of the k-th timed event of shot n
const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1), lerp = (a, b, k) => a + (b - a) * k;

let TX = [], look = null, after = null, VM = null;   // VM: 9:16 mapping of the current frame (landscape x, y → portrait), null in 16:9
// ———————————————— Screen text ————————————————
const vbox = (x, y, w, h, fill = C.uw, border = C.uk) => { pfb.rect(x + 1, y, w - 2, h, border); pfb.rect(x, y + 1, w, h - 2, border); pfb.rect(x + 1, y + 1, w - 2, h - 2, fill); };
const box = (x, y, w, h, fill = C.uw, border = C.uk) => { fb.rect(x + 1, y, w - 2, h, border); fb.rect(x, y + 1, w, h - 2, border); fb.rect(x + 1, y + 1, w - 2, h - 2, fill); };
const reg = (id, s, x0, y0, x1, y1) => TX.push({ id, text: s, x0: x0 * 6, y0: y0 * 6, x1: x1 * 6, y1: y1 * 6 });
// keyword: centred outlined text in the top band
function kw(id, s, { y = 12, col = C.uw, sc = 2 } = {}) {
  if (VM) { const units = s.includes('\n') ? s.split('\n') : s.replace(/ ([?!:;»])/g, '\u00a0$1').replace(/« /g, '«\u00a0').split(' ');   // what wrap() never breaks: a forced line, or a word with its « ? »
    let v = Math.min(sc * 2, Math.max(2, Math.floor(324 / Math.max(...units.map(u => textW(u, 1)))))), ls = wrap(s, 324 / v);
    const top = () => VM.top ? VM.top - 10 - ls.length * (LINE_H + 2) * v : VM.kwY ?? VM.Y(y);   // pixel shots: keywords go above the picture, never on it
    while (top() < 6 && v > 2) ls = wrap(s, 324 / --v);   // too tall for the band above the picture: smaller letters, never cut by the frame
    const Y0 = top();
    ls.forEach((l, i) => textOutlined(pfb, l, Math.round((360 - textW(l, v)) / 2), Y0 + i * (LINE_H + 2) * v, col, C.uk, v)); return; }
  const lines = wrap(s, 300 / sc);
  lines.forEach((l, i) => textOutlined(fb, l, Math.round((W - textW(l, sc)) / 2), y + i * (LINE_H + 2) * sc, col, C.uk, sc));
  const w = Math.max(...lines.map(l => textW(l, sc))), h = lines.length * (LINE_H + 2) * sc; reg(id, s, (W - w) / 2 - 2, y - 2, (W + w) / 2 + 2, y + h);
}
// stamp: double frame, pops in with a 2-px shake
function stamp(id, s, cx, cy, t0, t, col = C.cer, sc = 2) {
  if (VM) { const k = t - t0, sh = k < .15 ? (k < .07 ? 3 : -2) : 0, v = Math.min(sc * 2, Math.floor(320 / textW(s, 1))), w = textW(s, v) + 14, h = 7 * v + 14;
    const x = Math.max(6, Math.min(354 - w, Math.round(VM.X(cx) - w / 2))) + sh, y = (VM.bottom ? (VM.z === 1 ? VM.bottom + 10 : VM.bottom - h - 10) : Math.round(VM.Y(cy) - h / 2)) - sh;   // pixel shots: the stamp sits low, off the text (under a whole-shot picture)
    vbox(x - 3, y - 3, w + 6, h + 6, col, C.uk); vbox(x, y, w, h, C.uw, col); text(pfb, s, x + 7, y + 7, col, null, v); return; }
  const k = t - t0, sh = k < .15 ? (k < .07 ? 2 : -1) : 0;
  const w = textW(s, sc) + 10, h = 7 * sc + 10, x = Math.round(cx - w / 2) + sh, y = Math.round(cy - h / 2) - sh;
  box(x - 2, y - 2, w + 4, h + 4, col, C.uk); box(x, y, w, h, C.uw, col); text(fb, s, x + 5, y + 5, col, null, sc); reg(id, s, x, y, x + w, y + h);
}
// name label, lower left
function label(id, s, { x = 14, y = 124, col = C.uw, bg = C.uk } = {}) {
  if (VM) { const w = textW(s, 2) + 16, X = Math.max(8, Math.min(352 - w, VM.X(x))); vbox(X, VM.Y(y), w, 26, bg, col); text(pfb, s, X + 8, VM.Y(y) + 6, col, null, 2); return; } const w = textW(s) + 10; box(x, y, w, 15, bg, col); text(fb, s, x + 5, y + 4, col); reg(id, s, x, y, x + w, y + 15); }
// quote on a paper card, upper middle
function quote(id, s, y = 30) {
  if (VM) { const ls = wrap(s, 150), w = Math.max(...ls.map(l => textW(l, 2))) + 24, h = ls.length * LINE_H * 2 + 20, x = Math.round((360 - w) / 2), Y = VM.Y(y);
    vbox(x + 4, Y + 4, w, h, C.uk, C.uk); vbox(x, Y, w, h, C.sand, C.uk); ls.forEach((l, i) => text(pfb, l, x + 12, Y + 10 + i * LINE_H * 2, C.ink, null, 2)); return; }
  const lines = wrap(s, 250), w = Math.max(...lines.map(l => textW(l))) + 20, h = lines.length * LINE_H + 14, x = Math.round((W - w) / 2);
  box(x + 3, y + 3, w, h, C.uk, C.uk); box(x, y, w, h, C.sand, C.uk); lines.forEach((l, i) => text(fb, l, x + 10, y + 8 + i * LINE_H, C.ink)); reg(id, s, x, y, x + w, y + h);
}
function subtitle(t) {
  const c = CUES.find(c => t >= c.t0 && t < c.t1); if (!c) return;
  const lines = wrap(c.text, 290), w = Math.max(...lines.map(l => textW(l))) + 12, h = lines.length * LINE_H + 8;
  const x = Math.round((W - w) / 2), y = 172 - h; SUBBOX = { x0: x, y0: y, x1: x + w, y1: y + h, s: c.text }; INSUB = true;
  box(x, y, w, h); lines.forEach((l, i) => text(fb, l, Math.round((W - textW(l)) / 2), y + 5 + i * LINE_H, C.uk)); INSUB = false;
}
// ———————————————— Pixel shots ————————————————
const S = {};
const ev = (n, k) => E(n, k), on = (t, n, k, d = 0) => t >= E(n, k) - d;
const pop = (t, n, k, d = .25) => seg(t, E(n, k), E(n, k) + d);   // 0 → 1 just after event k
const at = (n, k) => E(n, k);
const LANG_EN = globalThis.__LANG_EN = DEC.langue === 'en' || location.pathname.includes('/en/');   /* the renderer serves the film folder at the root: the path never holds « /en/ », the EN decoupage.json says langue: 'en' (2026-12-07) */
const KEYSHOT = lt => fb.clear(C.key);   // vrai plein écran : vert pur, outils/incruste.py pose le vrai dessous ; nos textes restent dessus
const keyFrame = (x, y, w, h, border = C.uw) => { fb.rect(x - 4, y - 4, w + 8, h + 8, border); fb.rect(x, y, w, h, C.key); };   // une vraie image posée dans un plan pixel (rect = 05-rendu/reels_sujet.py, × 6)
const P_ = (kind, o = {}) => person(kind, o);

function breathe(t, k = 1) {   // k = 2 when the shot is shown small (9:16, whole shot): 1 px would be too little to see
  const dx = Math.round(Math.sin(t * .9) * 1.2 * k), dy = Math.round(Math.sin(t * .7 + 1) * 1.2 * k); if (!dx && !dy) return;
  const src = fb.d.slice(), w = fb.w, h = fb.h;
  for (let y = 0; y < h; y++) { const sy = Math.min(h - 1, Math.max(0, y - dy)); for (let x = 0; x < w; x++) fb.d[y * w + x] = src[sy * w + Math.min(w - 1, Math.max(0, x - dx))]; }
}
// ———————————————— Texts: [time, duration, slot, draw] — one text per slot at a time (the newest wins) ————————————————
const OV = [];
const ov = (t0, d, slot, f) => OV.push({ t0, d, slot, f });
const end = n => PL[n].fin, til = (n, k) => end(n) - at(n, k);   // a text stays until the end of its shot
const L2 = (fr, en) => LANG_EN ? en : fr;
// every text stays long enough to be read (readcheck : letters ÷ 15 + 1,5 s) : if its event comes late in the shot it starts earlier, if the shot is too short it runs over into the next one
const need = s => s.replace(/\s/g, '').length / 15 + 1.5 + .1;
const win = (n, t0, s) => { const e = end(n), R = need(s); if (e - t0 >= R) return [t0, e - t0]; const a = Math.max(PL[n].debut, e - R), d = Math.max(e - a, R); if (d - (e - a) < .5) { (window.__OVF ??= []).push([n, +(d - (e - a)).toFixed(2)]); return [a, e - a]; } return [a, d]; };   // a title carried less than 0,5 s into the next shot flashes over it (plan 37 → 38, 2026-12-06): it stays in its own shot
const OVR = (n, t0, slot, s, f) => { const [a, d] = win(n, t0, s); ov(a, d, slot, t => f(t, a)); };
const KW = (n, k, s, o = {}) => OVR(n, at(n, k), 'top', s, () => kw(n + '-' + k, s, o));
const LB = (n, k, s, o = {}) => OVR(n, at(n, k), 'label', s, () => label(n + 'l' + k, s, o));
const ST = (n, k, s, cx = 250, cy = 40, col = C.cer) => OVR(n, at(n, k), 'stamp', s, (t, a) => stamp(n + 's' + k, s, cx, cy, a, t, col));
const titleQ = (a, b = '?!') => { const sc = textW(a + b, 3) > 300 ? 2 : 3, w = textW(a + b, sc), x = Math.round((W - w) / 2); textOutlined(fb, a, x, 14, C.uw, C.uk, sc); textOutlined(fb, b, x + textW(a, sc), 14, b === '?' ? C.uw : C.mag, C.uk, sc); reg('titre' + a, a + b, x, 12, x + w, 40); };
const SH0 = n => PL[n].debut;
// la signature de la chaîne (fin maison, PRODUCTION « La fin d'une vidéo ») : « NAN, SÉRIEUX ?! », le « ?! » en magenta ; le fond se choisit dans le sujet
function signature(lt, bg = () => fb.clear(C.night)) { bg();
  const a = LANG_EN ? 'HOLD UP, ' : 'NAN, ', b = LANG_EN ? 'REALLY' : 'SÉRIEUX ', c = '?!', sc = 3, wa = textW(a + b + c, sc), x = Math.round(W / 2 - wa / 2), y = Math.round(H / 2 - 12);
  fb.rect(x - 14, y - 16, wa + 28, 52, C.uk); textOutlined(fb, a + b, x, y, C.uw, C.uk, sc); textOutlined(fb, c, x + textW(a + b, sc), y, lt > 1.7 ? C.mag : C.uw, C.uk, sc); }
// carte de chapitre générique (à habiller dans le sujet, loi du détail : CH_BG)
function chapterCard(k, a, b, lt) { (CH_BG ?? (() => fb.gradV(0, 0, W, H, [C.plum, C.night])))(k, lt);
  const sc = Math.max(...wrap(b, 260 / 3).map(l => textW(l, 3))) > 250 ? 2 : 3, ls = wrap(b, 260 / sc), w = Math.max(...ls.map(l => textW(l, sc))) + 24, h = (ls.length - 1) * (LINE_H + 2) * sc + 7 * sc + 20, x = Math.round((W - w) / 2), y = Math.round((H - h) / 2);
  box(x, y, w, h, C.uw, C.uk); ls.forEach((l, i) => text(fb, l, Math.round((W - textW(l, sc)) / 2), y + 10 + i * (LINE_H + 2) * sc, C.ink, null, sc));
  if (lt > .3) { fb.rect(x + 6, y - 14, textW(a, 1) + 10, 12, C.cer); text(fb, a, x + 11, y - 11, C.uw); } reg(k, b, x, y, x + w, y + h); }
let CH_BG = null;

// ================================ PROPRE AU SUJET ================================
// Exemple à remplacer (un plan pixel, une carte, la signature, deux textes). Règles : RENDU.md §3 bis (pixel qui raconte = aussi riche qu'un
// plan 3D, loi du détail), §4 (un mot-clé par phrase, jamais sous les sous-titres), STYLE.md §9 (pièges : glyphes, commentaires, PZ).
const CH = LANG_EN ? { c1: ['CHAPTER 1', 'THE TITLE'] } : { c1: ['CHAPITRE 1', 'LE TITRE'] };   // une entrée par carte de chapitre du découpage
for (const [k, [a, b]] of Object.entries(CH)) S[k] = (lt, t) => chapterCard(k, a, b, lt);
S['1'] = (lt, t) => { skyP(fb, 0, 112, [C.sky, C.skyL], t); hillsP(fb, 112, 16, [C.dgreen, C.green], 3, { trees: 6 }); grassP(fb, 112, 180, t); blitS(fb, P_('passant', { walk: true, f: t * 2 }), 60 + Math.round(lt * 20), 74, 2, false); };   // exemple : à remplacer
const SIG_PLAN = null;   // n° du plan de la signature (le dernier plan avant l'écran de fin), ex. '42'
if (SIG_PLAN) S[SIG_PLAN] = lt => signature(lt);
const NOSUB_PLANS = new Set([SIG_PLAN].filter(Boolean));   // plans sans sous-titre du narrateur (signature, vraie voix d'une personne)
const BREATHE = new Set(Object.keys(CH));   // plans pixel immobiles qui « respirent » (1 px, STYLE.md §9) : documents, cartes
// les textes : KW(plan, k-ième événement, texte, {sc, y, col}) · LB(plan, k, nom) · ST(plan, k, tampon, x, y) · OVR(plan, temps, slot, texte, dessin)
// KW('1', 0, L2('MOT-CLÉ', 'KEYWORD'), { sc: 3 });
// la miniature (?thumb) : le plan, l'instant, la caméra ; test de l'inconnu (GUIDE-MAISON §1) : logo, visage reconnaissable en gros plan, 2 à 3 mots
const THUMB = { plan: '1', dt: 1 };
function thumb() { const a = L2('DEUX OU TROIS ', 'TWO OR THREE '), b = L2('MOTS ?!', 'WORDS?!'), sc = 3; textOutlined(fb, a, 10, 6, C.uw, C.uk, sc); textOutlined(fb, b, 10, 36, C.mag, C.uk, sc); }
// ================================ FIN DU SUJET ================================
// ———————————————— Render ————————————————
window.DUR = CAR ? CAR.slides.length : V ? EXT.dur : DUR; window.EV = [];
window.TEXTS = t => { window.render(t); return TX; };
window.SUBTX = t => { window.render(t); return { tx: TXA, sub: SUBBOX }; };
function overlays(t) {
  const best = {}; for (const o of OV) if (t >= o.t0 && t < o.t0 + o.d && (!best[o.slot] || o.t0 >= best[o.slot].t0)) best[o.slot] = o;
  for (const o of Object.values(best)) o.f(t);
}
const hd = await initHD(document.getElementById('stage'));
// —— 9:16 extracts ——
// pixel shots in 9:16: z 2 = the 16:9 shot at its long-video pixel size, 180 px wide window centred on cx; z 1 = the whole shot (wide layouts)
const PZ = Object.fromEntries(DEC.plans.filter(p => p.style && p.style !== 'H').map(p => [String(p.plan), [1]])), IMG = { 2: [110, 360], 1: [200, 180] }, SUB_Y = 486;   // 9:16 (step 9, model L006): every pixel / real shot whole at zoom 1 (their green real stays whole), subtitles at y 486
function toFilm(t) { let u = t - EXT.hook.d; if (u < 0) return null; for (const [a, b] of EXT.segs) { if (u < b - a) return a + u; u -= b - a; } return null; }
function pasteZ(src, z, cx, y0, opaque) {   // landscape fb → portrait fb, zoom z, landscape column cx at the centre
  const x0 = 180 - cx * z;
  for (let y = 0; y < 180 * z; y++) { const Y = y0 + y; if (Y < 0 || Y >= 640) continue; const sy = (y / z) | 0;
    for (let X = 0; X < 360; X++) { const sx = ((X - x0) / z) | 0; if (sx < 0 || sx >= 320) continue; const c = src.d[sy * 320 + sx]; if (c !== T || opaque) pfb.d[Y * 360 + X] = c === T ? C.uk : c; } } }
function pasteRest(src) {   // overlay drawings that are not kw/stamp/label/quote (gauge, bubble, list): their bounding box, at ×2 when it fits
  let x0 = 320, y0 = 180, x1 = -1, y1 = -1;
  for (let y = 0; y < 180; y++) for (let x = 0; x < 320; x++) if (src.d[y * 320 + x] !== T) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 < 0) return; const z = x1 - x0 + 1 <= 170 ? 2 : 1, w = (x1 - x0 + 1) * z, X0 = Math.max(6, Math.min(354 - w, Math.round(VM.X((x0 + x1) / 2) - w / 2))), Y0 = VM.Y(y0);
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const c = src.d[y * 320 + x]; if (c === T) continue; for (let j = 0; j < z; j++) for (let i = 0; i < z; i++) pfb.px(X0 + (x - x0) * z + i, Y0 + (y - y0) * z + j, c); } }
function subV(t, y) {
  const c = CUES.find(c => t >= c.t0 && t < c.t1); if (!c) return;
  const lines = wrap(c.text, 165), w = Math.max(...lines.map(l => textW(l, 2))) + 16, h = lines.length * LINE_H * 2 + 10, x = Math.round((360 - w) / 2);
  vbox(x, y, w, h); lines.forEach((l, i) => text(pfb, l, Math.round((360 - textW(l, 2)) / 2), y + 6 + i * LINE_H * 2, C.uk, null, 2));
}
function cardV(s, k, end) {   // accroche (début) ou phrase de fin sur un fond simple, en gros (seulement si l'extrait n'a pas de scène d'accroche)
  pfb.clear(C.uk); const lines = wrap(s, 330 / 3), y0 = Math.max(24, 186 - lines.length * 32);
  lines.forEach((l, i) => textOutlined(pfb, l, Math.round((360 - textW(l, 3)) / 2), y0 + i * 32, C.uw, C.uk, 3));
  if (end) { const sig = LANG_EN ? 'HOLD UP, REALLY?!' : 'NAN, SÉRIEUX ?!'; textOutlined(pfb, sig, Math.round((360 - textW(sig, 3)) / 2), 584, C.mag, C.uk, 3); }
}
function hookV(t) {   // extract hook (09-export/extraits_sujet.py HOOK, outils/extraits.py): a moving scene of the film, its own texts,
  // the shock line word by word in other words than the voice, the hook voice as a subtitle (PRODUCTION.md step 9)
  const H_ = EXT.hook, [n, from, at0] = [...H_.scenes].reverse().find(s => t >= s[2]), tf = from + t - at0, sh = PL[n];
  if (hd && HD_PLANS.has(n)) { hd.lens(...(H_.zoom?.[n] ?? [])); hd.render(tf, n, tf - sh.debut, sh, E); hd.lens(); hd.canvas.style.visibility = 'visible'; pfb.clear(T); VM = { X: x => Math.round(x * 1.125), Y: y => Math.round(30 + y * 1.6) }; }
  else { if (hd) hd.canvas.style.visibility = 'hidden'; const [z, cx0 = 160] = H_.pz ?? PZ[n] ?? [2], [y0, ih] = IMG[z], cx = H_.pan ? Math.round(H_.pan[0] + (H_.pan[1] - H_.pan[0]) * Math.min(1, t / H_.d)) : cx0;   // pan = the frame glides over a still pixel shot, so the picture moves from frame 0
    fb.clear(C.uk); S[n](tf - sh.debut, tf, sh); pfb.clear(C.uk); pasteZ(fb, z, cx, y0, true); VM = { X: x => Math.round(180 + (x - cx) * z), Y: y => Math.round(y0 + y * z), top: y0, bottom: y0 + ih, z }; }
  if (H_.overlays) { fb.clear(T); overlays(tf); pasteRest(fb); }
  VM = null;
  const full = [0, 1].map(l => H_.words.filter(w => w[2] === l).map(w => w[0]).join(' ') + (l === 1 && H_.q !== false ? ' ?!' : '')), sc = Math.max(...full.map(x => textW(x, 4))) > 344 ? 3 : 4, last = H_.words[H_.words.length - 1];   // a line wider than the frame drops to scale 3
  full.forEach((f, l) => { const ws = H_.words.filter(w => w[2] === l && t >= w[1]); if (!ws.length) return;
    const x0 = Math.round((360 - textW(f, sc)) / 2), y = (H_.y ?? 40) + l * 44, xe = textOutlined(pfb, ws.map(w => w[0]).join(' '), x0, y, C.uw, C.uk, sc);
    if (l === 1 && H_.q !== false && t >= last[1]) textOutlined(pfb, '?!', xe + 3 * sc, y, C.mag, C.uk, sc); });
  if (t >= H_.words[0][1]) TX.push({ id: 'choc', text: full.join(' '), x0: 0, y0: 120, x1: 1080, y1: 120 + 88 * 3 });
  if (!NOSUB && t >= .25) { const lines = wrap(H_.text, 165), w = Math.max(...lines.map(l => textW(l, 2))) + 16, h = lines.length * LINE_H * 2 + 10, x = Math.round((360 - w) / 2);
    vbox(x, SUB_Y, w, h); lines.forEach((l, i) => text(pfb, l, Math.round((360 - textW(l, 2)) / 2), SUB_Y + 6 + i * LINE_H * 2, C.uk, null, 2)); }
  if (look && look.lutB) pout.present(pfb, look.lut, look.lutB, (x, y) => look.pick(x / 2, y / 2)); else pout.present(pfb, look ? look.lut : LUT.full);
  pout.show();
}
function renderCar(i) {   // carousel slide i: a frame of the film in 9:16 (no subtitle, no film overlay), the slide text on top.
  // Everything sits in the band y 55–505 of the 360×640 buffer: Instagram keeps that 4:5 crop (1080×1350, carrousel.sh), TikTok shows the whole 9:16.
  // TikTok safe zones: its top bar ends near y 45, its right-hand buttons start near y 350, its caption near y 483: the text block sits at y 64, the small line ends at y 476.
  const s = CAR.slides[Math.round(i) - 1], tf = s.t, sh = DEC.plans.find(p => tf < p.fin) || DEC.plans[DEC.plans.length - 1];
  if (hd && HD_PLANS.has(sh.plan)) { hd.lens(...(s.zoom ?? [])); hd.render(tf, sh.plan, tf - sh.debut, sh, E); hd.lens(); hd.canvas.style.visibility = 'visible'; pfb.clear(T); }
  // the text block on an ink plate (a busy façade behind thin outlined letters does not read on a phone); slide 1: bigger letters
  const sc0 = s.grand ? 4 : 3; let sc = sc0, ls = wrap(s.texte || '', 320 / sc); if (ls.length > 5) ls = wrap(s.texte, 320 / --sc);   // too long: one size down, never cut
  const lh = (LINE_H + 1) * sc, eh = s.etape ? 32 : 0, w = Math.max(s.etape ? textW(s.etape, 3) : 0, ...ls.map(l => textW(l, sc))) + 24, h = eh + ls.length * lh + 16, x = Math.round((360 - w) / 2), y = 64;
  if (!(hd && HD_PLANS.has(sh.plan))) { if (hd) hd.canvas.style.visibility = 'hidden'; const [z, cx = 160] = s.pz ?? [1], [y0] = IMG[z];   // pixel shots: the whole shot under the text block, lower when the block is tall
    fb.clear(C.uk); S[sh.plan](tf - sh.debut, tf, sh); pfb.clear(C.uk); pasteZ(fb, z, cx, z === 1 ? Math.max(y0 + 40, y + h + 10) : y0, true); }
  if (s.texte || s.etape) vbox(x, y, w, h, C.uk, C.uw);
  if (s.etape) text(pfb, s.etape, Math.round((360 - textW(s.etape, 3)) / 2), y + 9, C.cor, null, 3);
  ls.forEach((l, k) => text(pfb, l, Math.round((360 - textW(l, sc)) / 2), y + 9 + eh + k * lh, C.uw, null, sc));
  if (s.tampon) { const v = textW(s.tampon, 3) + 14 <= 330 ? 3 : 2, w = textW(s.tampon, v) + 14, h = 7 * v + 14, x = Math.round((360 - w) / 2), y = s.petit ? 372 : 420;   // a stamp, like the film's (cerise double frame): never wider than the frame, above the small line
    vbox(x - 3, y - 3, w + 6, h + 6, C.cer, C.uk); vbox(x, y, w, h, C.uw, C.cer); text(pfb, s.tampon, x + 7, y + 7, C.cer, null, v); }
  if (s.petit) { const ls = wrap(s.petit, 125),   // ≤ 266 px wide: ends left of TikTok's buttons (x 320)
     w = Math.max(...ls.map(l => textW(l, 2))) + 16, h = ls.length * LINE_H * 2 + 10, x = Math.round((360 - w) / 2), Y = 476 - h;
    vbox(x, Y, w, h, C.uk, C.uw); ls.forEach((l, k) => text(pfb, l, Math.round((360 - textW(l, 2)) / 2), Y + 6 + k * LINE_H * 2, C.uw, null, 2)); }
  if (look && look.lutB) pout.present(pfb, look.lut, look.lutB, (x, y) => look.pick(x / 2, y / 2)); else pout.present(pfb, look ? look.lut : LUT.full);
  pout.show();
}
function renderV(t) {
  const tf = toFilm(t);
  if (tf === null && t < EXT.hook.d && EXT.hook.scenes) return hookV(t);
  if (tf === null) { const end = t >= EXT.hook.d; if (hd) hd.canvas.style.visibility = 'hidden'; cardV(end ? EXT.end.text : EXT.hook.text, end ? t - (EXT.dur - EXT.end.d) : t, end); pout.present(pfb, LUT.full); pout.show(); return; }
  const sh = DEC.plans.find(p => tf < p.fin) || DEC.plans[DEC.plans.length - 1];
  if (hd && HD_PLANS.has(sh.plan)) { hd.render(tf, sh.plan, tf - sh.debut, sh, E); hd.canvas.style.visibility = 'visible'; pfb.clear(T); VM = { X: x => Math.round(x * 1.125), Y: y => Math.round(30 + y * 1.6), kwY: { '39': 160 }[sh.plan] }; }   // 39: under the 13-expert counter
  else { if (hd) hd.canvas.style.visibility = 'hidden'; const [z, cx = 160] = PZ[sh.plan] || [2], [y0, ih] = IMG[z];
    fb.clear(C.uk); S[sh.plan](tf - sh.debut, tf, sh); if (BREATHE.has(sh.plan)) breathe(tf, z === 1 ? 2 : 1); pfb.clear(C.uk); pasteZ(fb, z, cx, y0, true);
    VM = { X: x => Math.round(180 + (x - cx) * z), Y: y => Math.round(y0 + y * z), top: y0, bottom: y0 + ih, z }; }
  fb.clear(T); overlays(tf); pasteRest(fb);
  if (!NOSUB) subV(tf, SUB_Y); VM = null;
  if (look && look.lutB) pout.present(pfb, look.lut, look.lutB, (x, y) => look.pick(x / 2, y / 2)); else pout.present(pfb, look ? look.lut : LUT.full);
  pout.show();
}
window.PLAN_AT = t => (DEC.plans.find(p => t < p.fin) || DEC.plans[DEC.plans.length - 1]).plan;   // outils/physique.mjs
window.render = t => {
  TX = []; TXA = []; SUBBOX = null; look = null; after = null; window.__HD = null;
  if (CAR) return renderCar(t);
  if (V) return renderV(t);
  if (q.get('n')) { hd.render(t, q.get('n'), t, { debut: 0, fin: 6 }, () => 0); hd.canvas.style.visibility = 'visible'; fb.clear(T); out.present(fb, LUT.full); out.show(); return; }   // set previews ?n=vM1…
  if (q.has('thumb')) { const sh = PL[THUMB.plan], tt = sh.debut + THUMB.dt;
    if (HD_PLANS.has(sh.plan)) { if (THUMB.lens) hd.lens(...THUMB.lens); hd.render(tt, sh.plan, THUMB.dt, sh, E); hd.canvas.style.visibility = 'visible'; fb.clear(T); }
    else { hd.canvas.style.visibility = 'hidden'; fb.clear(C.uk); S[sh.plan](THUMB.dt, tt, sh); }
    thumb(); out.present(fb, LUT.full); out.show(); return; }
  const sh = DEC.plans.find(p => t < p.fin) || DEC.plans[DEC.plans.length - 1], card = sh.plan[0] === 'c';
  if (hd && HD_PLANS.has(sh.plan)) {   // 3D frame below, pixel texts and subtitles on top
    hd.render(t, sh.plan, t - sh.debut, sh, E); hd.canvas.style.visibility = 'visible';
    fb.clear(T); overlays(t); if (!NOSUB) subtitle(t);
    out.present(fb, LUT.full); out.show(); return;
  }
  if (hd) hd.canvas.style.visibility = 'hidden';
  fb.clear(C.uk);
  S[sh.plan](t - sh.debut, t, sh); if (BREATHE.has(sh.plan)) breathe(t);
  if (!card) { overlays(t); if (!NOSUB && !NOSUB_PLANS.has(sh.plan)) subtitle(t); }   // no narrator subtitle under Musk's own voice   // the signature stays clean
  if (look) out.present(fb, look.lut, look.lutB, look.pick); else out.present(fb, LUT.full);
  out.show(); if (after) after(canvas.getContext('2d'));
};
window.READY = true;
