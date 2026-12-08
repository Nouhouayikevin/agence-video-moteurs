// Paysage lointain (règle de Kev, 2026-12-08 : « le niveau de détail n'est pas seulement pour ce qui est proche, c'est aussi pour ce qui est loin » ;
// RENDU.md §3 bis, « Le fond aussi »). Comme les jeux qui affichent loin : des couches de cubes de plus en plus gros avec la distance (2 m, 5 m,
// 12 m, 16 m), dessinées en instances (un objet par couche pour la carte graphique) : collines, champs en parcelles, haies, bois de plusieurs essences,
// rivière, hameaux aux toits rouges et leur clocher, puis montagnes avec rochers et neige. Le lointain pâlit et bleuit avec la distance ; au-delà de
// 500 m, chaque colonne prend l'éclairage de la pente du terrain (sinon les marches font des rayures). Coût mesuré : ~25 % de rendu en plus.
// Mode d'emploi, dans le hd2d.js d'un épisode (scène extérieure) :
//   import { paysageLointain } from './hd/lointain.js';
//   paysageLointain(scene, { center: [cx, cz], skip: (x, z) => <true là où le décor proche existe déjà> }); camera.far = 12000; camera.updateProjectionMatrix();
// Réglages : r0 (où il commence, m), r1 (horizon, 7000), seed (un autre paysage). Avec le ciel physique (ciel.js) : le ciel et les nuages vont avec.
import * as THREE from 'three';
import { fbm, h2 } from './px.js';

const hex = c => new THREE.Color(c);
const P = {
  grass: ['#5f8f3a', '#6c9a40', '#7aa64a', '#557f34'], wheat: ['#d6b65a', '#c9a64c', '#e2c46a'], plowed: ['#7a5a3a', '#6a4c30', '#8a6844'],
  rape: ['#d8c83a', '#e4d24a'], meadow: ['#86ae52', '#93b85c'], forest: ['#2f5a2a', '#3a6a30', '#28502a', '#44723a'], autumn: ['#a8642a', '#b8862e', '#8c4a24'],
  rock: ['#7a7470', '#8a837c', '#6a6560'], snow: ['#f2f4f8', '#e4e8ef'], water: ['#3a6a8c', '#2f5e80'], wall: ['#efe6d6', '#e4d8c4'], roof: ['#a8432f', '#b85a3a', '#6a6a78'],
};
const pickC = (a, v) => a[Math.min(a.length - 1, Math.floor(v * a.length))];

export function paysageLointain(scene, o = {}) {
  const { center = [0, 0], r0 = 110, r1 = 7000, seed = 3, skip = () => false } = o;
  const [cx, cz] = center;
  // le relief (m) : collines douces près, puis une chaîne de montagnes au-delà de ~1,5 km (crêtes : bruit « ridged »)
  const ridge = (x, z) => 1 - Math.abs(fbm(x * .0011 + seed, z * .0011, 5) * 2 - 1);
  const H = (x, z) => { const d = Math.hypot(x - cx, z - cz);
    const hills = Math.max(0, (fbm(x * .0035 + seed, z * .0035, 4) - .3) * 70) * Math.min(1, .25 + (d - r0) / 300);
    const m = Math.min(1, Math.max(0, (d - 2600) / 2600)); return hills + Math.pow(ridge(x, z), 2.2) * 520 * m + m * 40; };   // montagnes loin (2,6 à 7 km) et plus basses : un horizon, pas un mur
  const river = (x, z) => Math.abs(fbm(x * .0016 + 9, z * .0016, 3) - .5);
  const village = (x, z) => { const gx = Math.floor(x / 420), gz = Math.floor(z / 420); if (h2(gx, gz, seed + 7) < .8) return null;
    const vx = (gx + .3 + h2(gx, gz, 8) * .4) * 420, vz = (gz + .3 + h2(gx, gz, 9) * .4) * 420; return Math.hypot(x - vx, z - vz) < 55 ? [vx, vz, gx, gz] : null; };

  const box = new THREE.BoxGeometry(1, 1, 1); box.translate(0, .5, 0);
  const mat = new THREE.MeshLambertMaterial();
  const cols = [], far = [], trees = [], houses = [], m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const add = (arr, x, y, z, sx, sy, sz, c) => arr.push([x, y, z, sx, sy, sz, c]);
  const rings = [[r0, 520, 2], [520, 1500, 5], [1500, 3200, 12], [3200, r1, 16]];
  for (const [ra, rb, c] of rings) {
    for (let x = cx - rb; x < cx + rb; x += c) for (let z = cz - rb; z < cz + rb; z += c) {
      const d = Math.hypot(x - cx, z - cz); if (d < ra || d >= rb || skip(x, z)) continue;
      let h = H(x, z); const sl = Math.abs(H(x + c, z) - h) + Math.abs(H(x, z + c) - h), nz = fbm(x * .02, z * .02, 2);
      let col;
      const riv = river(x, z) < .012 && h < 80;
      if (riv) { h = Math.max(0, h - 3); col = pickC(P.water, h2(x, z, 1)); }
      else if (h > 450 + nz * 90) col = pickC(P.snow, h2(x, z, 2));
      else if (h > 230 + nz * 60 || sl > c * 1.6) col = pickC(P.rock, nz);
      else {
        const fm = fbm(x * .004 + 21, z * .004, 4), fx = Math.floor((x + 1000) / 70), fz = Math.floor((z + 1000) / 48), fv = h2(fx, fz, 4);
        if (fm > .56 || h > 150) {   // bois : feuillus, conifères en altitude, quelques arbres d'automne
          col = pickC(h > 120 ? ['#24452a', '#2c4e30'] : P.forest, h2(x, z, 3));
          if (c <= 5) { const k = h2(x, z, 5), pin = h > 120 || h2(x, z, 15) > .8, cw = pin ? 2.4 + k * 1.6 : 4.5 + h2(x, z, 6) * 4, th = pin ? 8 + k * 6 : 4 + k * 3, y0 = h + (pin ? 1 : 3 + k * 2);   // couronnes larges (feuillus) ou étroites et hautes (conifères), posées sur un tronc
            if (h2(x, z, 16) < (c > 2 ? .55 : .35)) add(trees, x + (h2(x, z, 7) - .5) * c, y0, z + (h2(x, z, 8) - .5) * c, cw, th, cw, k > .93 ? pickC(P.autumn, h2(x, z, 9)) : pickC(h > 160 ? ['#1f3e24', '#28482c'] : P.forest, k)); }
        } else if (village(x, z)) col = pickC(P.meadow, nz);
        else col = fv < .28 ? pickC(P.wheat, h2(x, z, 1)) : fv < .45 ? pickC(P.plowed, (Math.floor(z / 3) % 2) ? .2 : .8) : fv < .52 ? pickC(P.rape, nz) : pickC(P.grass, nz);   // patchwork de parcelles
        if (c <= 5 && !village(x, z) && (Math.abs(x - fx * 70 + 1000) < c || Math.abs(z - fz * 48 + 1000) < c) && h2(fx, fz, 11) > .4) {   // haies entre les parcelles
          add(trees, x, h, z, c, 2.5 + h2(x, z, 12) * 2, c, pickC(P.forest, h2(x, z, 13))); }
      }
      const base = h - c * 3;
      const cc = hex(col).offsetHSL(0, 0, (h2(x, z, 14) - .5) * .04);
      if (c < 5) add(cols, x, base, z, c, h - base, c, cc);
      else { const n = new THREE.Vector3(-(H(x + c, z) - H(x - c, z)) / (2 * c), 1, -(H(x, z + c) - H(x, z - c)) / (2 * c)).normalize(); far.push([x, base, z, c, h - base, c, cc, n]); }   // au loin : la colonne prend la pente du terrain (sinon les marches font des rayures)
    }
  }
  // hameaux : maisons blanches aux toits rouges ou d'ardoise, un clocher par hameau
  const seen = new Set();
  for (let gx = Math.floor((cx - 1500) / 420); gx <= Math.floor((cx + 1500) / 420); gx++) for (let gz = Math.floor((cz - 1500) / 420); gz <= Math.floor((cz + 1500) / 420); gz++) {
    if (h2(gx, gz, seed + 7) < .8) continue; const vx = (gx + .3 + h2(gx, gz, 8) * .4) * 420, vz = (gz + .3 + h2(gx, gz, 9) * .4) * 420, dv = Math.hypot(vx - cx, vz - cz);
    if (dv < r0 + 60 || dv > 1500 || skip(vx, vz) || seen.has(gx + ',' + gz)) continue; seen.add(gx + ',' + gz);
    const n = 8 + Math.floor(h2(gx, gz, 10) * 14);
    for (let i = 0; i < n; i++) { const a = h2(i, gx, gz) * Math.PI * 2, r = 6 + h2(gz, i, gx) * 45, x = vx + Math.cos(a) * r, z = vz + Math.sin(a) * r, h = H(x, z);
      const w = 6 + h2(i, 1, gx) * 5, dd = 7 + h2(i, 2, gz) * 5, wh = 4 + h2(i, 3, gx) * 3;
      add(houses, x, h - 1, z, w, wh + 1, dd, hex(pickC(P.wall, h2(i, 4, gz))));
      add(houses, x, h + wh, z, w + .6, 2.6, dd + .6, hex(pickC(P.roof, h2(i, 5, gx)))); add(houses, x, h + wh + 2.6, z, w * .55, 1.6, dd + .6, hex(pickC(P.roof, h2(i, 5, gx)))); }
    const h = H(vx, vz); add(houses, vx, h - 1, vz, 5, 22, 5, hex('#d8d0c0')); add(houses, vx, h + 21, vz, 3.2, 9, 3.2, hex('#5a5a68'));
  }
  const haze = hex('#a9bcd4'), mix = (c, x, z) => { const d = Math.hypot(x - cx, z - cz); return (c instanceof THREE.Color ? c.clone() : hex(c)).lerp(haze, Math.min(.62, 1 - Math.exp(-Math.max(0, d - 300) / 5200))); };
  const inst = (arr, shadow, mt = mat) => { const m = new THREE.InstancedMesh(box, mt, arr.length);
    arr.forEach(([x, y, z, sx, sy, sz, c], i) => { m.setMatrixAt(i, m4.compose(p.set(x, y, z), q, s.set(sx, sy, sz))); m.setColorAt(i, mix(c, x, z)); });
    m.instanceMatrix.needsUpdate = true; m.instanceColor.needsUpdate = true; m.frustumCulled = false; m.castShadow = false; m.receiveShadow = shadow; scene.add(m); return m; };
  // au loin : toutes les faces d'une colonne reçoivent la normale du terrain (attribut tn ; l'échelle de l'instance est compensée, three.js la divise ensuite)
  const matFar = new THREE.MeshLambertMaterial();
  matFar.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 tn;').replace('#include <beginnormal_vertex>', 'vec3 objectNormal = tn;\n#ifdef USE_TANGENT\nvec3 objectTangent = vec3( tangent.xyz );\n#endif'); };
  const mf = inst(far, false, matFar), tn = new Float32Array(far.length * 3);
  far.forEach(([, , , sx, sy, sz, , n], i) => { tn[i * 3] = n.x * sx; tn[i * 3 + 1] = n.y * sy; tn[i * 3 + 2] = n.z * sz; });
  mf.geometry = box.clone(); mf.geometry.setAttribute('tn', new THREE.InstancedBufferAttribute(tn, 3));
  const out = { sol: inst(cols, false), loin: mf, arbres: inst(trees, false), hameaux: inst(houses, false), n: cols.length + far.length + trees.length + houses.length };
  return out;
}
