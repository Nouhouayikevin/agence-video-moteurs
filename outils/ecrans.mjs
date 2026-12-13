// Étape 5 : où sont les écrans verts des plans 3D (window.__KEY, écrit par le keyPass de hd2d.js), toutes les 1/3 s → 05-rendu/ecrans.json,
// lu par outils/reels.py ; outils/incruste.py pose chaque vrai extrait dans ces rectangles. Longue 16:9 ou LSO 9:16 (reconnu au dossier).
//   node ~/MyStudio/outils/ecrans.mjs [plan …] [--vite plan,plan]      (depuis le dossier de l'épisode ou d'un LSOn ; LEMO_ANGLE de la machine)
// Sans plan : chaque plan 3D (H) dont la description ou un événement du découpage parle du vrai (« VRAI », « vrai »).
// --vite : plans mesurés toutes les 1/12 s (une caméra qui fonce agrandit l'écran plus vite qu'une estimation à 1/3 s : 2 images noires vues).
// Mesurer quelques plans garde les autres déjà dans ecrans.json.
import fs from 'fs'; import os from 'os';
const A = process.argv.slice(2);
if (A.some(a => a === '-h' || a === '--help')) { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').filter(l => l.startsWith('//')).map(l => l.slice(3)).join('\n')); process.exit(0); }
if (!fs.existsSync('04-decoupage/decoupage.json') || !fs.existsSync('05-rendu/film')) { console.error('ERREUR : lancer depuis le dossier de l\'épisode ou du LSO (04-decoupage/decoupage.json et 05-rendu/film attendus)'); process.exit(1); }
const lso = (process.cwd().match(/\/(LSO\d)$/) || [])[1];
const iv = A.indexOf('--vite'), FAST = iv >= 0 ? (A[iv + 1] || '').split(',') : [];
const args = A.filter((a, i) => a !== '--vite' && (iv < 0 || i !== iv + 1));
const D = JSON.parse(fs.readFileSync('04-decoupage/decoupage.json', 'utf8'));
const vrai = p => /\bvrai\b|\breal\b/i.test(p.quoi + ' ' + (p.evenements || []).map(e => e.quoi).join(' '));
const PLANS = args.length ? args : D.plans.filter(p => p.style === 'H' && vrai(p)).map(p => String(p.plan));
for (const n of PLANS) if (!D.plans.some(x => String(x.plan) === n)) { console.error(`ERREUR : plan ${n} absent du découpage`); process.exit(1); }
const { openDemo, closeServer } = await import(os.homedir() + '/lemo-opuscar/core/render/page.mjs');
const { browser, page } = await openDemo(process.cwd() + '/05-rendu/film', lso ? { w: 1080, h: 1920, q: `v=1&ext=${lso}` } : { w: 1920, h: 1080 });
const out = fs.existsSync('05-rendu/ecrans.json') ? JSON.parse(fs.readFileSync('05-rendu/ecrans.json', 'utf8')) : {};
for (const n of PLANS) { const p = D.plans.find(x => String(x.plan) === n); out[n] = [];
  for (let t = p.debut + .02; t < p.fin; t += FAST.includes(n) ? 1 / 12 : 1 / 3) { const k = await page.evaluate(t => { window.render(t); return window.__KEY; }, t); if (k) out[n].push({ t: +t.toFixed(3), r: k }); }
  console.log(n, out[n].length, out[n][0]?.r ?? 'AUCUN ÉCRAN VERT'); }
fs.writeFileSync('05-rendu/ecrans.json', JSON.stringify(out)); await browser.close(); closeServer();
