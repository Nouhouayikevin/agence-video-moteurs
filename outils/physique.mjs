// Logique physique mesurée dans la 3D (Kev, 2026-11-17 : des gens qui rentrent dans les tables, la caisse, les caddies ; quelqu'un assis enfoncé dans un fauteuil).
// node ~/agence-video/outils/physique.mjs <dossier film> [--step 0.5] [--q "v=1&ext=LSO1"] [--size 1080x1920]
// Le film doit exposer window.__HD = { THREE, S, people } (hd2d.js, render()). Pour chaque personnage visible, toutes les <step> s :
//  - DEUX : deux personnes à moins de 0,35 m l'une de l'autre (corps l'un dans l'autre) ;
//  - DANS : quelque chose du décor à moins de 0,14 m du centre du corps (rayons horizontaux à 0,4 et 0,9 m) : il rentre dans un meuble, un caddie, la caisse, un mur ;
//  - SOUS : un objet du décor au-dessus de lui entre 0,25 et 1,1 m (rayon vers le haut) : il est dans une table, un comptoir, un fauteuil.
// Regroupé par plan ; chaque ligne est à vérifier sur les bandes à 0,2 s (un faux positif possible : quelqu'un assis sur une chaise).
if (process.argv.includes('--help')) { console.log((await import('fs')).readFileSync(new URL(import.meta.url), 'utf8').split('\n').filter((l, i, a) => a.slice(0, i + 1).every(x => x.startsWith('//'))).map(l => l.replace(/^\/\/ ?/, '')).join('\n')); process.exit(0); }   // quick help: the header, nothing run
const { openDemo, closeServer } = await import((await import('os')).homedir() + '/lemo-opuscar/core/render/page.mjs');   // ~ here or on the Google machine (2026-11-19: a /home/kev path broke it there)
const dir = process.argv[2], arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const STEP = +arg('--step', .5), [w, h] = arg('--size', '1920x1080').split('x').map(Number);
const { browser, page } = await openDemo(dir, { w, h, q: arg('--q', '') });
if (process.argv.includes('--sans-image')) await page.evaluate(() => { window.NODRAW = true; });   // films whose hd.render() honours window.NODRAW: scene placed, not drawn (L004 EN, 2026-11-19)
// the film by slices of 10 s, one progress line each (Kev, 2026-12-06: a check that ran 2 h without saying where it was)
const DUR = await page.evaluate(() => window.DUR), T0 = Date.now(); let out = [];
for (let a = 0; a <= DUR; a += 10) {
out = await page.evaluate(([STEP, a, b]) => {
  const res = window.__PHY ??= {};
  for (let t = a; t < b && t <= window.DUR; t += STEP) {
    window.render(t); const H = window.__HD; if (!H || !H.S) continue;
    const { THREE, S, people } = H; const vis = people.filter(p => { if (!p.visible) return false; let o = p; while (o.parent) { if (!o.visible) return false; o = o.parent; } return o === S; });
    if (!vis.length) continue;
    // a crowd (140 look-alikes) made the old per-mesh search quadratic: the people's meshes in one Set, and each person rays only the solids whose box is within 1.2 m (2026-12-06)
    const PS = new Set(); people.forEach(p => p.traverse(o => PS.add(o)));
    const solids = []; S.updateMatrixWorld(true); S.traverse(o => { if (o.isMesh && o.visible && !PS.has(o)) { let v = true, q = o; while (q) { if (!q.visible) { v = false; break; } q = q.parent; } if (v) solids.push([o, new THREE.Box3().setFromObject(o)]); } });
    const rc = new THREE.Raycaster(), pos = vis.map(p => p.getWorldPosition(new THREE.Vector3()));
    // giant meshes (the city: up to 1.9 M triangles) took 0.4 s per ray: their triangles go once into a 1 m grid (local space), a ray tests only its cells (2026-12-06)
    const G = window.__PHYG ??= new Map(), V = THREE.Vector3;
    const grid = o => { const mw = o.matrixWorld, sc = mw.getMaxScaleOnAxis(), k = o.geometry.uuid + '|' + sc.toFixed(4); let g = G.get(k); if (g) return g;
      const P = o.geometry.attributes.position, I = o.geometry.index, n = (I ? I.count : P.count) / 3, cs = 1 / sc, cells = new Map(), big = [], vi = j => I ? I.getX(j) : j;
      for (let f = 0; f < n; f++) { let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let v = 0; v < 3; v++) { const q = vi(3 * f + v), xyz = [P.getX(q), P.getY(q), P.getZ(q)]; for (let d = 0; d < 3; d++) { lo[d] = Math.min(lo[d], xyz[d]); hi[d] = Math.max(hi[d], xyz[d]); } }
        const a0 = lo.map(x => Math.floor(x / cs)), a1 = hi.map(x => Math.floor(x / cs)); if ((a1[0] - a0[0] + 1) * (a1[1] - a0[1] + 1) * (a1[2] - a0[2] + 1) > 512) { big.push(f); continue; }
        for (let x = a0[0]; x <= a1[0]; x++) for (let y = a0[1]; y <= a1[1]; y++) for (let z = a0[2]; z <= a1[2]; z++) { const kk = x + ',' + y + ',' + z; let c = cells.get(kk); if (!c) cells.set(kk, c = []); c.push(f); } }
      g = { cs, cells, big, P, vi }; G.set(k, g); return g; };
    const ray1 = (o, org, dir, far) => { const tri = (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3;
      if (tri < 20000 || o.isInstancedMesh || o.isSkinnedMesh) { rc.set(org, dir); rc.far = far; const h = rc.intersectObject(o, false)[0]; return h ? h.distance : null; }
      const g = grid(o), inv = o.matrixWorld.clone().invert(), lo = org.clone().applyMatrix4(inv), le = org.clone().addScaledVector(dir, far).applyMatrix4(inv), r = new THREE.Ray(lo, le.clone().sub(lo).normalize());
      const fs = new Set(g.big); for (let x = Math.floor(Math.min(lo.x, le.x) / g.cs); x <= Math.floor(Math.max(lo.x, le.x) / g.cs); x++) for (let y = Math.floor(Math.min(lo.y, le.y) / g.cs); y <= Math.floor(Math.max(lo.y, le.y) / g.cs); y++) for (let z = Math.floor(Math.min(lo.z, le.z) / g.cs); z <= Math.floor(Math.max(lo.z, le.z) / g.cs); z++) (g.cells.get(x + ',' + y + ',' + z) || []).forEach(f => fs.add(f));
      let best = null; const A = new V(), B = new V(), C = new V(), T = new V();
      for (const f of fs) { A.fromBufferAttribute(g.P, g.vi(3 * f)); B.fromBufferAttribute(g.P, g.vi(3 * f + 1)); C.fromBufferAttribute(g.P, g.vi(3 * f + 2)); if (r.intersectTriangle(A, B, C, false, T)) { const d = T.applyMatrix4(o.matrixWorld).distanceTo(org); if (d <= far && (best === null || d < best)) best = d; } }
      return best; };
    const first = (objs, org, dir, far) => { let h = null; for (const o of objs) { const d = ray1(o, org, dir, far); if (d !== null && (!h || d < h.distance)) h = { object: o, distance: d }; } return h; };
    const key = String(window.PLAN_AT ? window.PLAN_AT(t) : '?'), add = (k, s) => { const r = res[key + '|' + k] ??= { plan: key, k, t0: t, t1: t, s, n: 0 }; r.t1 = t; r.n++; };
    for (let i = 0; i < vis.length; i++) for (let j = i + 1; j < vis.length; j++) { const d = Math.hypot(pos[i].x - pos[j].x, pos[i].z - pos[j].z); if (d < .35 && Math.abs(pos[i].y - pos[j].y) < .5) add(`DEUX ${i}-${j}`, `${d.toFixed(2)} m`); }
    vis.forEach((p, i) => { const c = pos[i], near = solids.filter(([, bx]) => bx.distanceToPoint(c) < 1.2).map(([o]) => o);
      for (const y of [.4, .9]) for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const hit = first(near, new THREE.Vector3(c.x, c.y + y, c.z), new THREE.Vector3(dx, 0, dz), .14); if (hit) { add(`DANS ${i}`, `${hit.object.name || hit.object.type} à ${hit.distance.toFixed(2)} m, ${y} m de haut`); break; } }
      const up = first(near, new THREE.Vector3(c.x, c.y + .25, c.z), new THREE.Vector3(0, 1, 0), .85); if (up) add(`SOUS ${i}`, `objet à ${(up.distance + .25).toFixed(2)} m au-dessus des pieds`); });
  }
  return Object.values(res);
}, [STEP, a, Math.min(a + 10, DUR + STEP)]);
const done = Math.min(a + 10, DUR), el = (Date.now() - T0) / 1000;
console.log(`physique : ${done.toFixed(0)}/${DUR.toFixed(0)} s du film, ${out.length} point(s), ${Math.round(el)} s écoulées, reste ~${Math.round(el / done * (DUR - done))} s`);
}
await browser.close(); closeServer();
const mm = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
for (const r of out.sort((a, b) => a.t0 - b.t0)) console.log(`plan ${r.plan}  ${mm(r.t0)}–${mm(r.t1)}  ${r.k}  (${r.n}×)  ${r.s}`);
console.log(out.length ? `${out.length} point(s) à vérifier` : 'aucune collision mesurée');
process.exit(0);
