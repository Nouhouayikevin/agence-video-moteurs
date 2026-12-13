// hd2d.js — les décors 3D en voxel et les plans 3D (H) du film (gabarit commun : nan_serieux/style-hd2d/code/gabarit-hd2d.js, posé par
// outils/nouvel_episode.py). Décor et personnages en voxel (RENDU.md §3 bis), aucun flou (§3 ter), le fond jusqu'à l'horizon (hd/lointain.js),
// le ciel physique pour les extérieurs de jour (hd/ciel.js, §3 quater ; ses bibliothèques sont posées par outils/shaders.sh). Cubes de 10 cm.
// Le commun est en haut et en bas ; tout ce qui est propre au sujet est entre « PROPRE AU SUJET » et « FIN DU SUJET » : les décors (construits au
// premier plan qui les utilise : la page doit être prête vite), les aperçus (?n=v1…) et les plans SH['n'] du découpage.
// Pièges : style-hd2d/LISEZMOI.md « Pièges connus » (à relire avant d'écrire un plan).
import * as THREE from 'three';
import { makePost } from './hd/post_ts.js';
import { cielPhysique } from './hd/ciel.js';   // extérieurs de jour (RENDU.md §3 quater)
import { paysageLointain } from './hd/lointain.js';   // le fond jusqu'à l'horizon (RENDU.md §3 bis)
import { PX, texOf, ramp, billboard, glow, blob, woodPlanks, plaster, h2, vn2, fbm } from './hd/px.js';
import { sky, particles, beamCard } from './hd/fx.js';
import { RGB, T as TR, FB, C } from './px.js';
import { text, textW, wrap } from './font.js';
import { person, spr } from './art.js';
import { Grid, build, hex, jit, pick, PAL, blanc, ground, house, tree, palm, lampPost, bench, barrel, crate, voxCyl, hills, clouds, birds, flames, flameBook } from './decor-voxel.js';   // décor in voxel (style-hd2d/code, RENDU.md §3 bis)
import { voxelFacer } from './voxel.js';   // characters in voxel (style-hd2d/code)

const V = new URLSearchParams(location.search).has('v');   // 9:16 extracts: same shots, portrait frame (1080×1920)
const W = V ? 1080 : 1920, H = V ? 1920 : 1080, PPM = 22;   // sprite pixels per metre
const lerp = (a, b, k) => a + (b - a) * k, seg = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a))), eio = k => k < .5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2;
const key = (t, ks) => { // camera keyframes [[time, value]...] → eased value
  if (t <= ks[0][0]) return ks[0][1]; for (let i = 1; i < ks.length; i++) if (t < ks[i][0]) { const [a, va] = ks[i - 1], [b, vb] = ks[i], k = eio(seg(t, a, b)); return va.map((v, j) => lerp(v, vb[j], k)); }
  return ks[ks.length - 1][1]; };
export let HD_PLANS = new Set();
let EV = null;   // the event clock of the découpage, set by render(): pinned cards stay on the walls after the shot that pins them   // filled from decoupage.json (style 'H') by main.js
// main.js : const hd = await initHD(…) (le décor d'exemple attend le ciel physique)
export async function initHD(stage) {
  const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  stage.appendChild(renderer.domElement); renderer.domElement.style.width = W + 'px'; renderer.domElement.style.height = H + 'px';
  const camera = new THREE.PerspectiveCamera(30, W / H, .1, 2000);
  let NOW = 0;   // shot time, set before each frame: the camera « breathes » a few cm so no shot ever looks frozen (RENDU.md §4: new visual every ~2 s)
  let ZOOM = 1, AIM = null, POS = null, EXPO = 1;   // extract hooks (main.js hookV): narrow the lens, aim at the subject, move the camera, exposure
  const cam = (p, l, fov = 42) => { if (AIM) l = AIM; if (POS) p = POS; camera.position.set(p[0] + Math.sin(NOW * .45) * .025, p[1] + Math.sin(NOW * .31 + 1) * .015, p[2] + Math.sin(NOW * .27 + 2) * .02); camera.lookAt(...l); camera.fov = (V ? 2 * Math.atan(Math.tan(fov * Math.PI / 360) * 16 / 9 * .75 * 16 / 9) * 180 / Math.PI : fov) * ZOOM; camera.updateProjectionMatrix(); };

  // —— pixel sprites → textures ——
  const canvasOf = (s, map) => { const p = new PX(s.w, s.h); for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) { const c = s.d[y * s.w + x]; if (c !== TR) p.set(x, y, map ? map(c) : RGB[c]); } return p.done(); };
  const texCache = new Map();
  const tex = (k, mk, map) => { if (!texCache.has(k)) texCache.set(k, texOf(canvasOf(mk(), map))); return texCache.get(k); };
  const pT = (k, o = {}) => { const s = person(k, o); return tex(s, () => s); };   // keyed on art.js's cached drawing, never on o (style-hd2d/LISEZMOI.md, GPU memory)
  const bbP = (kind, o = {}, k = 1) => billboard(pT(kind, o), 22 / PPM * k, 34 / PPM * k, { ay: .04 });
  const setTex = (b, tx) => { b.material.map = tx; b.customDepthMaterial.map = tx; b.customDistanceMaterial.map = tx; };
  const put = (b, x, y, z, k = 1, flip = false, tx = null) => { b.visible = true; b.position.set(x, y, z); b.scale.set(flip ? -k : k, k, 1); if (tx) setTex(b, tx); return b; };
  const vox = voxelFacer(camera), faceList = [], face = () => vox.face(faceList);   // voxel.js header: replaces the camera-copying face()
  const reg = b => { faceList.push(b); return b; };
  // —— textures ——
  const pxTex = (cols, w, h, f, rep) => { const c = new PX(w, h), r = ramp(cols); c.fill((x, y) => r(f(x, y), x, y)); return texOf(c.done(), rep ? { repeat: rep } : {}); };
  const planks = (cols, rep = [3, 3], w = 96, h = 96) => texOf(woodPlanks(w, h, { cols }), { repeat: rep });
  const brick = rep => { const p = new PX(64, 64); for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) { const row = y >> 2, off = row % 2 ? 6 : 0, m = y % 4 === 3 || (x + off) % 12 === 11;
    p.set(x, y, m ? '#c0b0a0' : [['#a22633', '#be4a2f', '#733e39'][Math.floor(h2((x + off) / 12 | 0, row, 3) * 3)]][0]); } return texOf(p.done(), { repeat: rep }); };
  const concrete = rep => pxTex(['#5a6988', '#8b9bb4', '#a8b0c0', '#c0cbdc'], 64, 64, (x, y) => .35 + .4 * h2(x >> 1, y >> 1, 5), rep);
  const metal = rep => { const p = new PX(64, 64), r = ramp(['#3a4466', '#5a6988', '#8b9bb4']); p.fill((x, y) => x % 32 === 0 || y % 32 === 0 ? [36, 43, 68] : (x % 32 === 3 || x % 32 === 28) && (y % 32 === 3 || y % 32 === 28) ? [192, 203, 220] : r(.45 + .2 * h2(x, y, 2), x, y)); return texOf(p.done(), { repeat: rep }); };
  const corrug = rep => { const p = new PX(64, 32), r = ramp(['#4a5468', '#5a6988', '#748298', '#8b9bb4']); p.fill((x, y) => r(.5 + .38 * Math.sin(x * .39) + .04 * h2(x >> 1, y >> 2) - (y % 16 === 0 ? .2 : 0), x, y)); return texOf(p.done(), { repeat: rep }); };
  const curtain = rep => { const p = new PX(32, 64), r = ramp(['#3e2731', '#a22633', '#e43b44', '#f6757a']); p.fill((x, y) => r(.5 + .45 * Math.sin(x * .45) + .04 * h2(x, y), x, y)); return texOf(p.done(), { repeat: rep }); };
  const lam = o => new THREE.MeshLambertMaterial(o), basic = o => new THREE.MeshBasicMaterial(o);
  // live screens drawn with the indexed framebuffer: draw into .fb, then .flush()
  const screen = (w, h) => { const fb = new FB(w, h), c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), img = g.createImageData(w, h), tx = texOf(c);
    return { fb, tex: tx, flush() { const d = img.data; for (let i = 0; i < w * h; i++) { const k = fb.d[i]; if (k === TR) { d[i * 4 + 3] = 0; continue; } const [r, gg, b] = RGB[k]; d[i * 4] = r; d[i * 4 + 1] = gg; d[i * 4 + 2] = b; d[i * 4 + 3] = 255; } g.putImageData(img, 0, 0); tx.needsUpdate = true; } }; };
  const blitSprite = (f, sp, x, y) => { for (let yy = 0; yy < sp.h; yy++) for (let xx = 0; xx < sp.w; xx++) { const c = sp.d[yy * sp.w + xx]; if (c !== TR) f.px(x + xx, y + yy, c); } };
  const sign = (s, w, h, bg = C.sand, fg = C.ink, sc = 1) => { const sc0 = screen(w, h); sc0.fb.clear(bg); sc0.fb.rect(0, 0, w, 1, fg); sc0.fb.rect(0, h - 1, w, 1, fg); sc0.fb.rect(0, 0, 1, h, fg); sc0.fb.rect(w - 1, 0, 1, h, fg);
    s.split('\n').forEach((l, i, a) => text(sc0.fb, l, Math.round((w - textW(l, sc)) / 2), Math.round(h / 2 - a.length * 5 * sc + i * 10 * sc + 1), fg, null, sc)); sc0.flush(); return sc0.tex; };
  // —— geometry helpers ——
  const mesh = (sc, geo, mat, x, y, z, o = {}) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); if (o.ry) m.rotation.y = o.ry; if (o.rx) m.rotation.x = o.rx; if (o.rz) m.rotation.z = o.rz;
    m.castShadow = o.cast ?? true; m.receiveShadow = true; (o.parent ?? sc).add(m); return m; };
  const box = (sc, w, h, d, mat, x, y, z, o) => mesh(sc, new THREE.BoxGeometry(w, h, d), mat, x, y, z, o);
  const cyl = (sc, r0, r1, h, mat, x, y, z, o = {}) => mesh(sc, new THREE.CylinderGeometry(r0, r1, h, o.seg ?? 20), mat, x, y, z, o);
  const plane = (sc, w, h, mat, x, y, z, o = {}) => mesh(sc, new THREE.PlaneGeometry(w, h), mat, x, y, z, { cast: false, ...o });
  const room = (S, { w = 16, d = 12, h = 5, floor, back, left, right }) => {
    plane(S, w, d, floor, 0, 0, 0, { rx: -Math.PI / 2 });
    if (back) plane(S, w, h, back, 0, h / 2, -d / 2);
    if (left) plane(S, d, h, left, -w / 2, h / 2, 0, { ry: Math.PI / 2 });
    if (right) plane(S, d, h, right, w / 2, h / 2, 0, { ry: -Math.PI / 2 });
  };
  const light = (S, { hemi = ['#ffe8c8', '#3a2418', .9], sun = null, pts = [] }) => {
    const hl = new THREE.HemisphereLight(...hemi); S.add(hl); let s = null;
    if (sun) { s = new THREE.DirectionalLight(sun[0], sun[1]); s.position.set(...sun[2]); s.target.position.set(...(sun[3] ?? [0, 0, 0])); s.castShadow = true; s.shadow.mapSize.set(1024, 1024);
      Object.assign(s.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14 }); s.shadow.bias = -.0015; S.add(s, s.target); }
    const P = pts.map(([c, i, d, p]) => { const l = new THREE.PointLight(c, i, d, 2); l.position.set(...p); S.add(l); return l; });
    return { sun: s, pts: P, hemi: hl };
  };
  const dust = (S, box, col = [1, .9, .65], n = 140, a = .45) => { const d = particles(n, (i, t, o) => { const [x0, y0, z0, x1, y1, z1] = box;
    o.x = x0 + ((h2(i, 1) + t * .01 * (1 + h2(i, 5))) % 1) * (x1 - x0); o.y = y0 + ((h2(i, 2) + t * .02 * h2(i, 6)) % 1) * (y1 - y0); o.z = z0 + h2(i, 3) * (z1 - z0);
    o.a = a * (.5 + .5 * Math.sin(t * 1.3 + i)); o.s = .03; o.r = col[0]; o.g = col[1]; o.b = col[2]; }, { soft: 1 }); S.add(d); return d; };
  const shafts = (S, list, col, k) => list.map(([o, dir, len, w0, w1]) => { const b = beamCard(len, w0, w1, col, { k, fall: 1.1 }); b.userData.o = new THREE.Vector3(...o); b.userData.d = new THREE.Vector3(...dir).normalize(); S.add(b); return b; });
  const aimShafts = list => list.forEach(b => b.userData.aim(b.userData.o, b.userData.d, camera));
  // little props reused everywhere
  const WOOD = ['#3e2731', '#733e39', '#b86f50', '#d77643'], DARKW = ['#3e2731', '#5a3330', '#733e39', '#8a5040'];
  const table = (S, x, z, w = 2.4, d = 1.2, h = .85, mat = lam({ map: planks(WOOD, [1, 1], 64, 32) })) => { const g = new THREE.Group(); S.add(g); box(S, w, .08, d, mat, x, h, z, { parent: g }); for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) box(S, .08, h, .08, mat, x + a * (w / 2 - .1), h / 2, z + b * (d / 2 - .1), { parent: g }); return g; };
  const cage = (S, x, y, z, w = .6) => { const g = new THREE.Group(); g.position.set(x, y, z); S.add(g);
    const bars = new PX(24, 16); bars.fill((X, Y) => X % 3 === 0 || Y === 0 || Y === 15 ? [138, 155, 180] : null); const m = lam({ map: texOf(bars.done()), transparent: true, alphaTest: .5, side: THREE.DoubleSide });
    for (const [px, pz, ry] of [[0, w / 2, 0], [0, -w / 2, 0], [w / 2, 0, Math.PI / 2], [-w / 2, 0, Math.PI / 2]]) { const p = new THREE.Mesh(new THREE.PlaneGeometry(w, w * .66), m); p.position.set(px, w * .33, pz); p.rotation.y = ry; g.add(p); }
    const top = new THREE.Mesh(new THREE.BoxGeometry(w, .03, w), lam({ color: '#733e39' })); top.position.y = w * .66; g.add(top); const bot = top.clone(); bot.position.y = 0; g.add(bot); return g; };
  const sack = (S, x, z, r = .32, ry = 0) => { const m = mesh(S, new THREE.SphereGeometry(r, 10, 8), lam({ color: '#e8d6b0' }), x, r * .75, z, { ry }); m.scale.set(1, 1.25, .8); return m; };
  // détails communs (règle « réalisme et détails au maximum ») : cadres de fenêtre, suspensions, livres, tableaux, chaises
  const winFrame = (S, x, y, z, w, h, col = '#4a3226', ry = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.y = ry; S.add(g); const m = lam({ color: col });
    for (const [bw, bh, bx, by] of [[w + .16, .1, 0, h / 2], [w + .16, .14, 0, -h / 2], [.1, h, -w / 2, 0], [.1, h, w / 2, 0], [.05, h, 0, 0], [w, .05, 0, 0]]) box(S, bw, bh, .08, m, bx, by, .04, { parent: g }); return g; };
  const pendant = (S, x, y, z, col = '#ffd890', shade = '#2c5238') => { box(S, .015, 1.2, .015, lam({ color: '#181425' }), x, y + .6, z, { cast: false }); mesh(S, new THREE.ConeGeometry(.28, .22, 16, 1, true), lam({ color: shade, side: THREE.DoubleSide }), x, y, z, { cast: false });
    const g = glow(col, .7, .7); g.position.set(x, y - .1, z); S.add(g); };
  const booksTex = seed => { const p = new PX(64, 32); p.fill(() => [74, 50, 38]); for (let row = 0; row < 2; row++) { let x = 1; while (x < 62) { const w = 2 + Math.floor(h2(x, row, seed) * 3), hh = 10 + Math.floor(h2(row, x, seed) * 5);
      p.rect(x, row * 16 + 15 - hh, w, hh, [[122, 34, 40], [38, 72, 110], [62, 110, 70], [180, 150, 90], [90, 60, 40], [40, 40, 60]][Math.floor(h2(x, seed, 3) * 6)]); p.rect(x, row * 16 + 15 - hh + 2, w, 1, [220, 200, 140]); x += w + (h2(x, 9) > .85 ? 2 : 0); } p.rect(0, row * 16 + 15, 64, 1, [40, 26, 20]); } return texOf(p.done()); };
  const painting = seed => { const p = new PX(40, 30), sk = ramp(['#86b4c4', '#cfe0e0']), gr = ramp(['#3e5a3a', '#6a8a4a', '#a8a868']); p.fill((x, y) => { const hz = 16 + Math.sin(x * .2 + seed) * 3; return y < hz ? sk(y / hz, x, y) : gr(.2 + vn2(x * .2, y * .2, seed) * .7, x, y); });
    for (let i = 0; i < 4; i++) p.ellipse(6 + i * 9 + h2(i, seed) * 3, 14, 3, 4, [50, 80, 50]); p.rect(0, 0, 40, 2, [200, 160, 60]); p.rect(0, 28, 40, 2, [200, 160, 60]); p.rect(0, 0, 2, 30, [200, 160, 60]); p.rect(38, 0, 2, 30, [200, 160, 60]); return texOf(p.done()); };
  const chair = (S, x, z, ry, col = '#5a3330') => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; S.add(g); const m = lam({ color: col }); box(S, .45, .06, .45, m, 0, .47, 0, { parent: g }); box(S, .45, .55, .05, m, 0, .78, -.2, { parent: g });
    for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) box(S, .04, .47, .04, m, a * .19, .23, b * .19, { parent: g }); return g; };


  // —— façade texture: crème / ocre / vert pâle, 12 px per metre ; floors of windows (frames, shutters, sills, geraniums), cornices, a darker plinth ——
  const facade = (wM, hM, o = {}) => { const k = 12, w = Math.round(wM * k), h = Math.round(hM * k), p = new PX(w, h), seed = o.seed ?? 1;
    const wall = ramp(o.wall ?? ['#b8a27a', '#cdb88e', '#ddc9a0', '#e9dab4']), fl = o.floors ?? 5, fh = (h - 12) / fl;
    p.fill((x, y) => { let v = .55 + (vn2(x * .08, y * .08, seed) - .5) * .35 + (h2(x, y, seed) > .97 ? -.2 : 0); if (y > h - 14) v -= .35; return wall(v, x, y); });
    for (let f = 0; f <= fl; f++) { const y = Math.round(h - 14 - f * fh); p.rect(0, y - 2, w, 2, [150, 130, 100]); p.rect(0, y - 3, w, 1, [236, 226, 200]); }   // cornices
    p.rect(0, 0, w, 6, [120, 100, 80]); p.rect(0, 6, w, 2, [236, 226, 200]);                                                 // top cornice
    const nw = Math.max(2, Math.floor(wM / 2.6)), gap = w / nw;
    for (let f = 0; f < fl; f++) for (let i = 0; i < nw; i++) { const x = Math.round(i * gap + gap / 2 - 6), y = Math.round(h - 14 - (f + 1) * fh + fh * .22), ww = 12, wh = Math.round(fh * .55);
      if (f === 0 && i % 3 === 1) { p.rect(x - 1, y - 2, ww + 2, h - 14 - y + 2, [70, 50, 40]); p.rect(x + 1, y, ww - 2, h - 14 - y, [110, 70, 50]); p.rect(x + 5, y + 3, 2, h - 20 - y, [80, 50, 36]); continue; }   // porte
      p.rect(x - 1, y - 1, ww + 2, wh + 2, [240, 236, 224]);                                                                   // frame
      for (let yy = 0; yy < wh; yy++) for (let xx = 0; xx < ww; xx++) p.set(x + xx, y + yy, yy < wh * .3 && xx < 4 ? [150, 190, 210] : xx === 5 || xx === 6 || yy === Math.round(wh * .45) ? [240, 236, 224] : [46, 62, 92]);   // glass + glazing bars
      const sh = o.shutters ?? [74, 120, 80]; if (h2(i, f, seed) > .3) { p.rect(x - 5, y - 1, 4, wh + 2, sh); p.rect(x + ww + 1, y - 1, 4, wh + 2, sh); for (let yy = 1; yy < wh; yy += 2) { p.set(x - 4, y + yy, [40, 80, 50]); p.set(x + ww + 2, y + yy, [40, 80, 50]); } }
      p.rect(x - 2, y + wh + 1, ww + 4, 2, [210, 200, 180]);                                                                   // sill
      if (h2(f, i, seed + 3) > .55) for (let g = 0; g < 5; g++) { p.set(x + g * 3, y + wh - 1, [60, 120, 50]); p.set(x + g * 3 + 1, y + wh - 2, h2(g, i) > .4 ? [226, 59, 68] : [246, 117, 122]); }   // géraniums
      if (h2(i + 9, f, seed) > .82) p.rect(x + 1, y + 1, ww - 2, Math.round(wh * .4), [235, 228, 210]);                       // a curtain
    }
    return texOf(p.done()); };
  const building = (S, x, z, wM, hM, ry, o = {}) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; S.add(g);
    plane(S, wM, hM, lam({ map: facade(wM, hM, o) }), 0, hM / 2, 0, { parent: g });
    box(S, wM + .4, .5, 1.4, lam({ color: '#6a5a52' }), 0, hM + .2, -.5, { parent: g });                                    // roof edge
    mesh(S, new THREE.BoxGeometry(wM + .4, 2.6, 4), lam({ map: texOf(shinglesTile(), { repeat: [wM / 2, 1] }) }), 0, hM + 1.2, -2.4, { parent: g, rx: -.55 });   // tile roof
    for (let c = 0; c < Math.floor(wM / 5); c++) { box(S, .7, 1.8, .7, lam({ color: '#8a4a3a' }), -wM / 2 + 2.5 + c * 5, hM + 1.6, -1.6, { parent: g }); box(S, .8, .12, .8, lam({ color: '#3e2731' }), -wM / 2 + 2.5 + c * 5, hM + 2.55, -1.6, { parent: g }); }   // chimneys
    return g; };

  const post = makePost(renderer, new THREE.Scene(), camera, W, H, { ssaa: 1 });
  post.bloom.strength = .45; post.bloom.radius = .7; post.bloom.threshold = .88;
  const VG = post.vig.uniforms; VG.amt.value = .42; VG.warm.value = .05; VG.contrast.value = .18; VG.sat.value = 1.15;
  post.dof.sansFlou = true;   // no blur at all (RENDU.md §3 ter, Kev's rule since 2026-11-03)
  const hide = list => list.forEach(b => b.visible = false);
  const crowdOf = (S, n) => { const a = []; for (let i = 0; i < n; i++) { const b = reg(bbP('passant')); b.visible = false; S.add(b); a.push(b); } return a; };
  const tileCol = (x, z, a, b) => jit(hex(((Math.floor(x / 3) + Math.floor(z / 3)) & 1) ? a : b), .05, h2(x, z, 9));

  const LANG_EN = globalThis.__LANG_EN ?? location.pathname.includes('/en/');   // the EN film is a copy of this folder: the texts drawn in the sets follow its language (set by main.js from decoupage.json)
  const add = (S, g, o = {}) => { const m = build(g, o); m.castShadow = !o.unlit; m.receiveShadow = true; S.add(m); return m; };
  const SH = {};
  // ———————— the real shots (04-decoupage/decoupage.json, style H) ————————
  const SPOT = new THREE.SpotLight('#fff4e0', 0, 30, .3, .5, 1.2); SPOT.castShadow = true;
  const dim = (S, d, at = null, from = [2, 7, 4], I = 40, shadow = true) => { if (SPOT.parent !== S) S.add(SPOT, SPOT.target); SPOT.castShadow = shadow;
    S.traverse(o => { if (!o.isLight || o === SPOT) return; if (o.userData.i0 === undefined) o.userData.i0 = o.intensity; o.intensity = o.userData.i0 * (1 - d * .94); });
    SPOT.intensity = at ? d * I : 0; if (at) { SPOT.position.set(at[0] + from[0], from[1], at[2] + from[2]); SPOT.target.position.set(...at); } return S; };
  const undim = S => dim(S, 0);
  const K2 = (t, sh, a, b) => key(t, [[sh.debut, a], [sh.fin, b]]);   // a camera move over the whole shot

  // ================================ PROPRE AU SUJET ================================
  // Exemple à remplacer : un décor extérieur de jour (sol, maison, arbres, paysage lointain, ciel physique), un aperçu et un plan.
  const X = { scene: new THREE.Scene(), ppl: [] };
  const buildX = async () => { const S = X.scene;
    X.rig = light(S, { hemi: ['#f0f4ff', '#5a5a4a', .85], sun: ['#fff4e0', 2.2, [14, 26, 18], [0, 0, 0]] }); Object.assign(X.rig.sun.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26 });
    const g = new Grid(), gl = new Grid();
    ground(g, -150, 150, -150, 150, (x, z) => Math.abs(z - 30) < 12 ? 'road' : Math.abs(z - 30) < 16 ? 'walk' : 'grass');
    house(g, gl, { x: -40, z: -60, w: 70, d: 50, h: 48, kind: 'timber', seed: 3 }); house(g, gl, { x: 50, z: -55, w: 60, d: 45, h: 40, kind: 'brick', seed: 7 });
    add(S, g); add(S, gl, { unlit: true });
    for (const [x, z, k] of [[-80, -20, 1], [100, -10, 2], [-110, 60, 3]]) { const t = tree(k, 1); add(S, t.trunk, { ox: x * .1, oz: z * .1 }); add(S, t.crown, { ox: x * .1, oz: z * .1 }); }   // arbres placés à la main, hors des trajets
    paysageLointain(S, { center: [0, 0], skip: (x, z) => Math.abs(x) < 15 && Math.abs(z) < 15 });
    X.ciel = await cielPhysique(renderer, S, camera, W, H, { sun: X.rig.sun, hemi: X.rig.hemi });   // remplace le dôme de ciel et le brouillard
    X.ppl = crowdOf(S, 6); };
  await buildX();   // un seul décor ici ; plusieurs décors : les construire au premier plan qui s'en sert (style-hd2d « Pièges connus »)
  const village = t => { hide(X.ppl); return X.scene; };
  const xp = (i, kind, x, z, o = {}) => put(X.ppl[i], x, o.y ?? (o.sit ? .1 : 0), z, o.k ?? 1.3, !!o.flip, pT(kind, { f: o.f ?? 0, walk: !!o.walk, arms: o.arms ?? 'down', back: !!o.back }));
  // aperçus (?n=v1) : un regard par décor, pour la revue avant le découpage
  SH.v1 = (t, lt) => { const S = village(t); xp(0, 'passant', -1 + lt * .4, 2.6, { walk: true, f: t * 1.5 }); cam([-6, 1.7, 9], [0, 1.6, 0], 44); return S; };
  // les plans du découpage (style H) : SH['n'] = (t, lt, sh, E) => { …; return scène }   E(plan, k) = temps du k-ième événement
  SH['1'] = (t, lt, sh, E) => { const S = village(t); xp(0, 'passant', -2 + seg(t, sh.debut, sh.fin) * 3, 2.6, { walk: true, f: t * 1.5 }); cam(K2(t, sh, [-6, 1.7, 9], [-4, 1.6, 7]), [0, 1.5, 0], 44); return S; };
  // ================================ FIN DU SUJET ================================

  // —— the real clips go INTO our sets: their screens are painted pure green (#00FF00) after the post-processing, depth-tested, so nothing
  // (bloom, vignette, tone mapping) touches the key ; outils/incruste.py puts the clip under it (05-rendu/reels.json, rect = window.__KEY) ——
  const KEYMAT = new THREE.MeshBasicMaterial({ color: 0x00ff00, toneMapped: false }), DEPTHONLY = new THREE.MeshBasicMaterial({ colorWrite: false });
  let KEYS = [];
  const keyOn = (...ms) => { KEYS = ms.filter(Boolean); KEYS.forEach(m => m.layers.enable(1)); };
  const keyPass = S => { window.__KEY = null; if (!KEYS.length) return; const sz = new THREE.Vector2(); renderer.getSize(sz);
    const bg = S.background; S.background = null; renderer.autoClear = false; renderer.clearDepth(); const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping;
    S.overrideMaterial = DEPTHONLY; camera.layers.set(0); renderer.render(S, camera); S.overrideMaterial = null;
    const saved = KEYS.map(m => m.material); KEYS.forEach(m => m.material = KEYMAT); camera.layers.set(1); renderer.render(S, camera); KEYS.forEach((m, i) => m.material = saved[i]);
    camera.layers.set(0); renderer.toneMapping = tm; renderer.autoClear = true; S.background = bg;
    const box = [1e9, 1e9, -1e9, -1e9], v = new THREE.Vector3(); for (const m of KEYS) { const g = m.geometry; g.computeBoundingBox(); const b = g.boundingBox;
      for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { v.set(x, y, z).applyMatrix4(m.matrixWorld).project(camera); const px = (v.x + 1) / 2 * sz.x, py = (1 - v.y) / 2 * sz.y; box[0] = Math.min(box[0], px); box[1] = Math.min(box[1], py); box[2] = Math.max(box[2], px); box[3] = Math.max(box[3], py); } }
    window.__KEY = [Math.round(box[0]), Math.round(box[1]), Math.round(box[2] - box[0]), Math.round(box[3] - box[1])];
    KEYS.forEach(m => m.layers.disable(1)); KEYS = []; };
  for (const n of Object.keys(SH)) if (!n.startsWith('v')) HD_PLANS.add(n);
  function render(t, n, lt, sh, E) {
    renderer.toneMappingExposure = 1.05;
    NOW = t; EV = E; if (render.n !== n) { SH[n](sh.debut, 0, sh, E); vox.startShot(); render.n = n; }   // where everyone faces is fixed by the camera at the shot's first frame
    const S = SH[n](t, lt, sh, E); face(); renderer.toneMappingExposure *= EXPO; window.__HD = { THREE, S, people: faceList };   // read by outils/physique.mjs (collisions), no effect on the picture
    if (window.NODRAW) { S.updateMatrixWorld(true); return; }   // outils/physique.mjs --sans-image: the scene placed, not drawn (fast without a GPU)
    if (S.userData.ciel ?? (S === X.scene && X.ciel)) (S.userData.ciel ?? X.ciel).render();   // extérieur de jour : le ciel physique rend la scène (ciel.js)
    else { post.dof.scene = S; if (post.dof.ao) post.dof.ao.scene = S; post.composer.render(); }
    keyPass(S);
  }
  return { canvas: renderer.domElement, render, lens: (z = 1, aim = null, pos = null, expo = 1) => { ZOOM = z; AIM = aim; POS = pos; EXPO = expo; } };
}
