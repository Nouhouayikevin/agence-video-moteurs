// art.js — les dessins pixel communs (personnages, animaux, objets, fonds), dessinés en code dans le framebuffer indexé (px.js).
// Référence de l'agence (style-pixel/code), recopiée dans chaque film par outils/nouvel_episode.py ; un dessin propre au sujet s'ajoute dans la copie de l'épisode.
import { FB, T, C, W, H, bayer, hash } from './px.js';

export const K = C.ink;
const memo = new Map();
const cached = (key, fn) => { if (!memo.has(key)) memo.set(key, fn()); return memo.get(key); };
export function spr(w, h) { const s = new FB(w, h); s.clear(T); return s; }
// 1-px ink outline around every opaque shape of a sprite
export function outline(s, c = K) {
  const o = s.d.slice();
  for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) {
    if (s.d[y * s.w + x] !== T) continue;
    if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => s.get(x + dx, y + dy) !== T)) o[y * s.w + x] = c;
  }
  s.d.set(o); return s;
}
// blit at an integer scale k (whole sprite scaled evenly)
export function blitS(fb, s, x, y, k = 1, flip = false, map = null) {
  x = Math.round(x); y = Math.round(y);
  for (let sy = 0; sy < s.h; sy++) for (let sx = 0; sx < s.w; sx++) {
    let c = s.d[sy * s.w + (flip ? s.w - 1 - sx : sx)]; if (c === T) continue;
    if (map) c = map(c);
    if (k === 1) fb.px(x + sx, y + sy, c); else fb.rect(x + sx * k, y + sy * k, k, k, c);
  }
}
export function ell(fb, cx, cy, rx, ry, c) {
  for (let y = Math.floor(-ry); y <= ry; y++) for (let x = Math.floor(-rx); x <= rx; x++)
    if ((x * x) / (rx * rx) + (y * y) / (ry * ry) <= 1) fb.px(cx + x, cy + y, typeof c === 'function' ? c(cx + x, cy + y, x, y) : c);
}
export function poly(fb, pts, c) {   // scanline polygon fill
  const ys = pts.map(p => p[1]), y0 = Math.floor(Math.min(...ys)), y1 = Math.ceil(Math.max(...ys));
  for (let y = y0; y <= y1; y++) {
    const xs = [];
    for (let i = 0; i < pts.length; i++) { const [ax, ay] = pts[i], [bx, by] = pts[(i + 1) % pts.length];
      if ((ay <= y + .5 && by > y + .5) || (by <= y + .5 && ay > y + .5)) xs.push(ax + (y + .5 - ay) / (by - ay) * (bx - ax)); }
    xs.sort((a, b) => a - b);
    for (let i = 0; i + 1 < xs.length; i += 2) for (let x = Math.round(xs[i]); x < Math.round(xs[i + 1]); x++) fb.px(x, y, typeof c === 'function' ? c(x, y) : c);
  }
}
// whole-frame camera zoom by an integer factor around (cx, cy): every pixel doubles evenly
export function zoomFB(fb, cx, cy, z) {
  if (z <= 1) return; const src = fb.d.slice();
  const x0 = Math.round(cx - W / 2 / z), y0 = Math.round(cy - H / 2 / z);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const sx = Math.min(W - 1, Math.max(0, x0 + Math.floor(x / z))), sy = Math.min(H - 1, Math.max(0, y0 + Math.floor(y / z)));
    fb.d[y * W + x] = src[sy * W + sx];
  }
}

// ———————————————— Pigeon (side view, facing right) ————————————————
// peck: head down to the screen; hero: the little white feather; gold: gold-tipped beak (ORCON, 1948); wing: wings up; old: greyer, a bit rounder
export function pigeon({ f = 0, peck = false, hero = false, gold = false, wing = false, blink = false, old = false, turn = false, sad = false, vest = false } = {}) {
  const fq = Math.floor(((f % 1) + 1) % 1 * 2);
  return cached(`pg${fq}${peck}${hero}${gold}${wing}${blink}${old}${turn}${sad}${vest}`, () => {
    const s = spr(28, 24), body = old ? C.silver : C.steel, back = old ? C.steel : C.slate;
    // tail
    poly(s, [[1, 12], [7, 11], [8, 15], [2, 16]], back); s.hline(1, 3, 15, C.ink); s.hline(1, 3, 12, C.dslate);
    // body
    ell(s, 13, 14, 8.5, 5.5, (x, y, dx, dy) => dy > 2 ? C.silver : body);
    // folded wing with its two black bars
    if (!wing) { ell(s, 11, 13, 6, 3.5, back); s.line(8, 12, 14, 13, C.ink); s.line(7, 14, 13, 15, C.ink); s.hline(4, 9, 15, C.dslate); }
    else { poly(s, [[8, 11], [3, 1], [9, 3], [16, 10]], back); s.line(5, 4, 11, 9, C.ink); s.line(7, 3, 13, 8, C.silver); }
    // neck: iridescent green-purple
    const hx = peck ? 23 : 21, hy = peck ? 12 : 6;
    for (let i = 0; i <= 6; i++) { const k = i / 6, x = 17 + (hx - 17) * k, y = 11 + (hy - 11) * k;
      s.rect(x - 2, y - 1, 4, 3, i < 2 ? C.plum : i < 4 ? C.green : C.teal); }
    // head
    ell(s, hx, hy, 3.5, 3.2, (x, y, dx, dy) => dy < -1 ? C.silver : body);
    const ex = hx + (turn ? 0 : 1), ey = hy - 1;
    if (blink) s.hline(ex - 1, ex + 1, ey, C.dslate); else { s.px(ex, ey, C.orange); s.px(ex + (turn ? 0 : 1), ey, C.ink); }
    if (sad) s.px(ex - 1, ey - 1, C.dslate);
    // beak (white cere at the base); gold tip for ORCON
    const bx = hx + 3, by = hy + (peck ? 1 : 0);
    if (!turn) { s.px(bx, by - 1, C.white); s.hline(bx, bx + 2, by, gold ? C.amber : C.dslate); s.px(bx + 2, by, gold ? C.yellow : C.dslate); }
    else s.px(hx, hy + 2, C.dslate);
    if (hero) { s.px(hx - 1, hy - 4, C.white); s.px(hx - 2, hy - 5, C.white); s.px(hx - 1, hy - 5, C.uw); }
    if (vest) { ell(s, 13, 14, 7, 4.5, (x, y, dx, dy) => Math.abs(dx) < 4.5 ? C.crimson : T); s.vline(13, 10, 18, C.rust); }   // the little vest (1940)
    // feet
    const st = fq ? 1 : 0; s.vline(11, 19, 21, C.pink); s.vline(15 + st, 19, 21, C.pink); s.hline(11, 13, 21, C.pink); s.hline(15 + st, 17 + st, 21, C.pink);
    return outline(s);
  });
}
// big hero pigeon head, three-quarter view, for the still close-ups (shots 1, 59)
export function bigPigeon(fb, cx, cy, { blink = false, look = 0 } = {}) {
  const s = cached(`bigp${blink}${look}`, () => {
    const s = spr(120, 110), hx = 54, hy = 46;
    // shoulders + neck sheen
    for (let y = 70; y < 110; y++) for (let x = -50; x <= 50; x++) { const e = (x * x) / 2500 + ((y - 112) ** 2) / 1600; if (e > 1) continue;
      s.px(hx + x, y, (x * 3 + y * 2) % 11 === 0 ? C.dslate : y < 84 ? C.steel : C.slate); }
    for (let y = hy + 10; y < 96; y++) { const w = 18 + (y - hy) * .35; for (let x = -w; x <= w; x++) { const g = (x + y * .6) / 9;
      s.px(hx + x, y, Math.sin(g) > .35 ? C.green : Math.sin(g) < -.45 ? C.plum : x > w * .5 ? C.teal : C.dgreen); } }
    // head
    for (let y = -30; y <= 26; y++) for (let x = -30; x <= 32; x++) { const e = (x * x) / 900 + (y * y) / 784; if (e > 1) continue;
      s.px(hx + x, hy + y, y < -14 ? C.silver : x > 14 && y > 0 ? C.slate : (x - y * 2) % 13 === 0 ? C.silver : C.steel); }
    // the eye: orange ring, black pupil, highlight
    const ex = hx + 6 + look * 2, ey = hy - 4;
    ell(s, ex, ey, 9, 9, C.uk);
    if (blink) { s.hline(ex - 9, ex + 9, ey, C.dslate); s.hline(ex - 8, ex + 8, ey + 1, C.ink); ell(s, ex, ey - 3, 9, 4, C.steel); }
    else { ell(s, ex, ey, 7.5, 7.5, C.orange); ell(s, ex, ey, 6, 6, C.amber); ell(s, ex + look, ey, 3.5, 3.5, C.ink); s.rect(ex - 4, ey - 5, 3, 3, C.white); s.px(ex + 3, ey + 3, C.white); }
    // beak toward camera-right, white cere
    ell(s, hx + 30, hy + 2, 6, 4, C.white); ell(s, hx + 30, hy + 3, 5, 3, C.silver);
    poly(s, [[hx + 30, hy + 4], [hx + 52, hy + 9], [hx + 51, hy + 12], [hx + 31, hy + 11]], C.dslate);
    s.hline(hx + 32, hx + 48, hy + 8, C.slate); s.px(hx + 50, hy + 10, C.ink);
    // the little white feather
    poly(s, [[hx - 4, hy - 28], [hx + 2, hy - 42], [hx + 6, hy - 40], [hx + 2, hy - 27]], C.uw); s.line(hx - 1, hy - 29, hx + 3, hy - 39, C.silver);
    return outline(s);
  });
  blitS(fb, s, cx - 54, cy - 46);
}

// ———————————————— People (side view, facing right) ————————————————
// kind → [jacket, jacket shade, trousers, hair, extra]; arms: 'down' | 'point' | 'cross' | 'up' | 'hold' | 'write' | 'mouth'
const LOOK = {
  skinner: { coat: [C.uw, C.silver], pants: C.dslate, hair: C.dbrown, glasses: true, tie: C.crimson },
  breland: { coat: [C.crimson, C.rust], pants: C.tan, hair: C.amber },
  victor: { coat: [C.tan, C.brown], pants: C.dbrown, hair: C.dbrown, hat: C.dbrown },
  officer: { coat: [C.navy, C.night], pants: C.navy, hair: C.dbrown, cap: true },
  taylor: { coat: [C.navy, C.night], pants: C.navy, hair: C.amber, cap: true, glasses: true },
  expert: { coat: [C.dslate, C.night], pants: C.night, hair: C.silver, tie: C.navy },
  hyde: { coat: [C.sand, C.tan], pants: C.tan, hair: C.ink, tie: C.crimson, mous: true },
  mit: { coat: [C.brown, C.dbrown], pants: C.dslate, hair: C.dbrown, bow: true, glasses: true },
  engineer: { coat: [C.blue, C.navy], pants: C.navy, hair: C.dbrown, cap2: C.navy },
  operator: { coat: [C.navy, C.night], pants: C.navy, hair: C.ink, phones: true },
  daughter: { coat: [C.rose, C.plum], pants: C.plum, hair: C.silver, bun: true, dress: true },
  student: { coat: [C.amber, C.orange], pants: C.navy, hair: C.dbrown },
  clerk: { coat: [C.uw, C.silver], pants: C.dslate, hair: C.ink, tie: C.navy },
  // L001 (Berlin 1904 → 2019)
  osten: { coat: [C.dslate, C.night], pants: C.night, hair: C.uw, beard: C.uw, brim: C.ink, long: true },            // von Osten : barbe blanche, grand chapeau noir à larges bords
  schillings: { coat: [C.kh, C.khD], pants: C.khD, hair: C.dbrown, hat: C.khK, mous: true },                         // l'explorateur : tenue de voyage, chapeau mou
  pfungst: { coat: [C.slate, C.dslate], pants: C.dslate, hair: C.dbrown, tie: C.navy, bandage: true },                // jeune, sérieux, carnet ; un pansement (morsure)
  stumpf: { coat: [C.dbrown, C.umber], pants: C.umber, hair: C.silver, beard: C.silver, glasses: true },              // Carl Stumpf : lunettes rondes, barbe grise
  cirque: { coat: [C.red, C.crimson], pants: C.ink, hair: C.ink, top: C.ink, mous: true, long: true },               // le directeur de cirque : habit rouge, haut-de-forme
  zoo: { coat: [C.green, C.dgreen], pants: C.dslate, hair: C.steel, beard: C.steel },
  veto: { coat: [C.brown, C.dbrown], pants: C.dslate, hair: C.dbrown, bag: true },
  militaire: { coat: [C.navy, C.night], pants: C.navy, hair: C.silver, mous: true },                                   // sans insigne réel
  comte: { coat: [C.plum, C.ink], pants: C.ink, hair: C.silver, cane: true, tie: C.uw },
  prof: { coat: [C.dslate, C.night], pants: C.night, hair: C.dbrown, glasses: true, tie: C.crimson },
  krall: { coat: [C.night, C.ink], pants: C.dslate, hair: C.dbrown, mous: true, chain: true, tie: C.amber },
  maeterlinck: { coat: [C.slate, C.dslate], pants: C.dslate, hair: C.silver, brim: C.dslate, tie: C.uw },
  visiteur: { coat: [C.tan, C.brown], pants: C.dbrown, hair: C.dbrown, hat: C.dbrown },
  visiteuse: { coat: [C.blue, C.navy], pants: C.navy, hair: C.dbrown, bun: true, dress: true },
  dresseur: { coat: [C.green, C.dgreen], pants: C.brown, hair: C.ink, cap2: C.ink },
  enfant: { coat: [C.orange, C.rust], pants: C.navy, hair: C.amber, kid: true },
  chercheur: { coat: [C.teal, C.dgreen], pants: C.blue, hair: C.dbrown },                                              // 2019, générique
  chercheuse: { coat: [C.uw, C.silver], pants: C.dslate, hair: C.ink, bun: true },
  // L006 (Black Friday): no logo anywhere ; New York 1869, 1939, Philadelphia 1961, today, China
  passant: { coat: [C.teal, C.dgreen], pants: C.tan, hair: C.dbrown, tie: C.amber },          // L003: well-dressed passers-by, Palo Alto 1969
  passante: { coat: [C.amber, C.orange], pants: C.amber, hair: C.amber, bun: true, dress: true },
  uncle: { coat: [C.amber, C.brown], pants: C.tan, hair: C.ink, glasses: true },
  gould: { coat: [C.night, C.ink], pants: C.night, hair: C.ink, beard: C.ink, top: C.ink },                 // Jay Gould: small, black beard
  fisk: { coat: [C.amber, C.brown], pants: C.dslate, hair: C.amber, mous: true, top: C.night },              // Jim Fisk: big waistcoat, moustache
  corbin: { coat: [C.dslate, C.night], pants: C.dslate, hair: C.silver, beard: C.silver },                   // Abel Corbin: older, white whiskers
  grant: { coat: [C.navy, C.night], pants: C.night, hair: C.dbrown, beard: C.dbrown },                       // the president: beard, dark suit
  broker: { coat: [C.dslate, C.night], pants: C.night, hair: C.dbrown, tie: C.crimson, top: C.ink },         // brokers of the Gold Room
  fdr: { coat: [C.dslate, C.night], pants: C.dslate, hair: C.silver, glasses: true, tie: C.navy },           // Roosevelt: round glasses
  merchant: { coat: [C.brown, C.dbrown], pants: C.dslate, hair: C.dbrown, apron: C.white },                  // shopkeepers 1939 / 1961
  cop: { coat: [C.navy, C.night], pants: C.navy, hair: C.dbrown, cap2: C.navy },                             // Philadelphia policeman, plain cap, no badge text
  client: { coat: [C.crimson, C.rust], pants: C.navy, hair: C.dbrown },                                      // today's shopper (hoodie): always likeable
  froid: { coat: [C.teal, C.dgreen], pants: C.dslate, hair: C.dbrown, cap2: C.crimson },                     // the 5 a.m. queue: coat and beanie
  froide: { coat: [C.plum, C.rose], pants: C.plum, hair: C.amber, cap2: C.cer, dress: true },
  enquete: { coat: [C.sand, C.tan], pants: C.dslate, hair: C.dbrown, glasses: true },                        // the price investigator, notebook
  couture: { coat: [C.rose, C.plum], pants: C.plum, hair: C.ink, bun: true, dress: true, apron: C.uw },      // repair workshop
  livreur: { coat: [C.yellow, C.amber], pants: C.navy, hair: C.ink, cap2: C.yellow },                        // delivery riders, 11/11
  goldman: { coat: [C.dslate, C.night], pants: C.dslate, hair: C.dbrown, mous: true, hat: C.dbrown },                       // the grocer who invented the trolley (LSO1)
  etud: { coat: [C.uw, C.silver], pants: C.navy, hair: C.ink },
  pnj: { coat: [C.teal, C.cyan], pants: C.tan, hair: C.dbrown, cap2: C.orange, beard: C.dbrown },             // L007: the NPC (invented): faded Hawaiian-blue shirt, cap, stubble
  sosie: { coat: [C.slate, C.steel], pants: C.tan, hair: C.dbrown, cap2: C.cer, bag: true },                 // L007: the 140 look-alikes of our city (magenta cap, shopping bag)
  joueur: { coat: [C.crimson, C.rust], pants: C.navy, hair: C.ink, phones: true },                           // L007: the player in the living room (hoodie, headset)
  touriste: { coat: [C.amber, C.yellow], pants: C.tan, hair: C.silver },
  bostrom: { coat: [C.night, C.ink], pants: C.night, hair: C.sand, bald: true, glasses: true, rim: C.silver, tie: C.skyL },   // Nick Bostrom (checked next to his Wikimedia portrait): bald top, light short sides, rimless glasses, dark jacket, light blue shirt
  musk: { coat: [C.dslate, C.night], pants: C.night, hair: C.dbrown, tie: C.uw },                       // Elon Musk at the Code Conference 2016 (checked on musk-code 2:29): dark suit, open white shirt, short brown hair
  kipping: { coat: [C.skyL, C.sky], pants: C.navy, hair: C.ink, quiff: true, glasses: true, rim: C.dslate },   // rim one tone lighter than his black hair: in voxel, black frames + black hair read as a mask (review V2)          // David Kipping (checked next to his 2023 Wikimedia photo): black hair brushed up, black glasses, light blue shirt
  narrateur: { coat: [C.cer, C.crimson], pants: C.ink, hair: C.dbrown, phones: true, mic: true },          // the narrator, seen for the first time (the end): our magenta, a headset, a microphone
  heros: { coat: [C.uw, C.silver], pants: C.dslate, hair: C.ink, tie: C.ink },                          // a movie hero being fired
  patron: { coat: [C.dslate, C.night], pants: C.night, hair: C.silver, tie: C.crimson, glasses: true },
  dev: { coat: [C.green, C.dgreen], pants: C.navy, hair: C.dbrown, glasses: true },
  ado: { coat: [C.blue, C.navy], pants: C.dslate, hair: C.dbrown, kid: true },                           // L007 LSO1: the 12-year-old player of 1998 (oversized tee)
  mere: { coat: [C.rose, C.plum], pants: C.dslate, hair: C.dbrown, bun: true },                          // his mother in the hallway
  mantis: { coat: [C.dslate, C.night], pants: C.night, hair: C.dslate, mask: true, long: true },         // the boss, our voxel version: gas mask, long dark coat (no costume copy)
  snake: { coat: [C.slate, C.dslate], pants: C.slate, hair: C.dbrown, bandana: C.navy },
  knight: { coat: [C.silver, C.steel], pants: C.steel, hair: C.steel },        // LSO2: a knight in mail, the helmet in place of hair
  knight2: { coat: [C.cer, C.steel], pants: C.steel, hair: C.steel },          // a knight with a red tabard
  healer: { coat: [C.uw, C.silver], pants: C.uw, hair: C.amber, long: true },  // the healer, white robe
  truman: { coat: [C.skyL, C.sky], pants: C.tan, hair: C.dbrown, tie: C.navy },                          // L007 LSO3: the man of the TV town (invented, no actor's likeness): light shirt, tie
  psy: { coat: [C.brown, C.dbrown], pants: C.dslate, hair: C.dslate, glasses: true },                     // the psychiatrist (shown from behind or from afar: no portrait of a real person)
  philo: { coat: [C.teal, C.dgreen], pants: C.dslate, hair: C.ink, beard: C.ink },                         // his brother the philosopher (same rule)
  patient: { coat: [C.plum, C.rose], pants: C.navy, hair: C.dbrown },                                      // a patient: soft colours, always from behind, never a joke
  roi: { coat: [C.crimson, C.cer], pants: C.night, hair: C.silver, beard: C.silver, crown: true, long: true },   // L007 LSO4: the king of the online world (invented look: red coat, white beard, crown)
  demon: { coat: [C.crimson, C.rust], pants: C.rust, hair: C.ink, horns: true },                               // the demons summoned on the crowd
  fuyard: { coat: [C.brown, C.dbrown], pants: C.dbrown, hair: C.dbrown },      // the runner (his bundle is drawn by the shot)
  farceur: { coat: [C.plum, C.night], pants: C.night, hair: C.ink },           // the prankster, purple hood                 // the spy: grey sneaking suit, bandana                      // the developer who wrote the notes (invented, no studio badge)                                     // L007: the old man in shorts (identical passers-by)                                              // Nanjing students, 1993
};
const HAIRV = [C.silver, C.ink, C.dbrown, C.steel];
export function person(kind, { f = 0, walk = false, arms = 'down', v = 0, laugh = false, sit = false, back = false } = {}) {
  const fq = walk ? Math.floor(((f % 1) + 1) % 1 * 4) : 0, af = Math.floor(((f % 1) + 1) % 1 * 2);
  return cached(`p${kind}${fq}${walk}${arms}${v}${laugh}${sit}${back}${arms === 'write' || arms === 'up' ? af : 0}`, () => {
    const s = spr(22, 34), L = LOOK[kind], top = sit ? 11 : 7, legY = top + 13;
    const hair = kind === 'expert' ? HAIRV[v % 4] : L.hair;
    // legs
    const sw = walk ? [0, 2, 0, -2][fq] : 0;
    if (L.dress) { poly(s, [[7, legY - 1], [15, legY - 1], [17, legY + 7], [5, legY + 7]], L.coat[0]); s.rect(8, legY + 7, 2, 4, C.skin); s.rect(12, legY + 7, 2, 4, C.skin); s.rect(7, legY + 11, 4, 2, C.ink); s.rect(12, legY + 11, 4, 2, C.ink); }
    else if (!sit) { s.rect(8 + sw, legY, 3, 11, L.pants); s.rect(11 - sw, legY, 3, 11, L.pants); s.vline(11 - sw, legY, legY + 10, C.ink === L.pants ? C.night : L.pants);
      s.rect(7 + sw, legY + 11, 5, 2, C.ink); s.rect(11 - sw, legY + 11, 5, 2, C.ink); }
    else { s.rect(8, legY, 9, 3, L.pants); s.rect(14, legY + 3, 3, 8, L.pants); s.rect(14, legY + 11, 5, 2, C.ink); }
    // torso (lab coat / jacket goes a bit lower)
    const long = kind === 'skinner' || kind === 'victor' || L.long;
    s.rect(7, top + 5, 9, long ? 13 : 9, L.coat[0]); s.rect(7, top + 5, 2, long ? 13 : 9, L.coat[1]);
    if (L.tie) { s.vline(12, top + 5, top + 9, L.tie); s.px(11, top + 5, C.uw); s.px(13, top + 5, C.uw); }
    if (L.bow) { s.px(11, top + 5, C.crimson); s.px(13, top + 5, C.crimson); s.px(12, top + 5, C.cer); }
    if (kind === 'skinner') { s.vline(12, top + 10, top + 17, C.silver); s.px(14, top + 9, C.blue); }   // coat edge, pen in the pocket
    if (kind === 'officer' || kind === 'taylor') { s.px(13, top + 7, C.yellow); s.px(13, top + 10, C.yellow); }   // plain buttons, no insignia
    // arms
    const A = L.coat[1];
    if (arms === 'point') { s.rect(14, top + 6, 6, 2, A); s.px(20, top + 6, C.skin); }
    else if (arms === 'cross') { s.rect(9, top + 8, 7, 2, A); s.rect(14, top + 9, 2, 1, C.skin); }
    else if (arms === 'up') { s.rect(14, top + 1 - af, 2, 6, A); s.rect(14, top - 1 - af, 2, 2, C.skin); s.rect(6, top + 1 + af, 2, 6, A); s.rect(6, top - 1 + af, 2, 2, C.skin); }
    else if (arms === 'hold') { s.rect(13, top + 7, 6, 2, A); s.rect(18, top + 6, 2, 3, C.skin); }
    else if (arms === 'write') { s.rect(13, top + 8, 5, 2, A); s.px(18, top + 9 + af, C.skin); }
    else if (arms === 'low') { s.rect(13, top + 7, 2, 7, A); s.rect(14, top + 13, 3, 2, A); s.rect(16, top + 13, 2, 3, C.skin); }   // reaching down and forward (holds a hoof)
    else if (arms === 'mouth') { s.rect(13, top + 6, 2, 4, A); s.rect(13, top + 3, 2, 3, C.skin); }
    else { s.rect(10, top + 6, 3, 7, A); s.rect(10, top + 13, 3, 2, C.skin); }
    // head
    s.rect(9, top, 6, 6, C.skin); s.rect(9, top + 4, 2, 2, C.skinS);
    if (laugh) { s.hline(12, 13, top + 2, C.ink); s.rect(12, top + 4, 3, 1, C.crimson); s.px(14, top + 3, C.skinS); } else s.px(13, top + 2, C.ink);   // laugh: squinting eye, open mouth
    if (L.glasses) { const g = L.rim ?? C.ink; for (const [x, y] of [[12, 1], [13, 1], [14, 1], [12, 3], [13, 3], [14, 3], [12, 2], [14, 2], [11, 2], [10, 2]]) s.px(x, top + y, g); s.px(13, top + 2, C.ink); }   // a rectangular frame around the eye, its arm to the ear (review 2026-12-06: the old diamond read as a black cross)
    if (L.mous) s.hline(12, 15, top + 4, C.ink);
    if (L.crown) { s.hline(9, 14, top - 1, C.amber); for (const x of [9, 11, 14]) s.px(x, top - 2, C.amber); s.px(12, top - 1, C.cer); }   // L007 LSO4: the king's crown
    if (L.horns) { s.px(9, top - 2, C.uw); s.px(9, top - 1, C.uw); s.px(14, top - 2, C.uw); s.px(14, top - 1, C.uw); s.rect(9, top + 1, 6, 4, C.crimson); s.px(13, top + 2, C.yellow); }   // the demons: red face, yellow eye, horns
    if (L.mask) { s.rect(9, top, 6, 6, C.dslate); s.rect(11, top + 1, 2, 2, C.amber); s.rect(13, top + 1, 2, 2, C.amber); s.rect(11, top + 4, 3, 2, C.steel); s.px(12, top + 5, C.ink); s.vline(10, top + 5, top + 8, C.steel); }   // L007 LSO1: gas mask, two amber lenses, the filter and its hose
    if (L.apron) { s.rect(9, top + 9, 6, 9 + (L.dress ? 0 : 3), L.apron); s.hline(8, 15, top + 9, C.silver); s.vline(14, top + 10, top + 16, C.silver); }   // L006: apron over the clothes (shopkeepers, the seamstress)
    if (L.beard) { s.rect(11, top + 3, 4, 4, L.beard); s.rect(10, top + 4, 2, 2, L.beard); s.px(13, top + 4, C.skinS); }   // beard (mouth just visible)
    if (L.bandage) { s.rect(9, top + 12, 4, 3, C.uw); s.px(10, top + 13, C.silver); }                                     // bandaged hand (bitten)
    if (L.bag) { s.rect(4, top + 12, 5, 4, C.dbrown); s.hline(5, 7, top + 11, C.ink); }                                   // vet's bag
    if (L.cane) { s.vline(17, top + 12, top + 26, C.dbrown); s.px(17, top + 11, C.amber); }
    if (L.chain) { s.line(8, top + 10, 12, top + 11, C.amber); }
    // hair / hats
    if (L.brim) { s.rect(8, top - 4, 8, 4, L.brim); s.hline(4, 19, top, L.brim); s.hline(5, 18, top + 1, L.brim); s.hline(8, 15, top - 1, C.dslate); }   // grand chapeau à larges bords
    else if (L.top) { s.rect(9, top - 7, 6, 7, L.top); s.hline(7, 16, top, L.top); s.hline(9, 14, top - 2, C.crimson); }   // haut-de-forme
    else if (L.hat) { s.rect(8, top - 3, 8, 3, L.hat); s.hline(6, 17, top, L.hat); s.hline(8, 15, top - 1, C.ink); }
    else if (L.cap) { s.rect(8, top - 2, 8, 2, C.uw); s.hline(12, 16, top, C.ink); }
    else if (L.cap2) { s.rect(8, top - 2, 7, 2, L.cap2); s.hline(13, 16, top, L.cap2); }
    else if (L.bald) { s.vline(9, top + 1, top + 3, hair); s.px(10, top + 1, hair); s.px(9, top, C.skinS); }   // L007: bald on top, short hair on the sides (Bostrom)
    else if (L.quiff) { s.rect(9, top - 2, 6, 3, hair); s.px(14, top - 3, hair); s.px(12, top - 3, hair); s.vline(9, top, top + 2, hair); }   // L007: hair brushed up (Kipping)
    else { s.rect(9, top - 1, 6, 2, hair); s.vline(9, top, top + 3, hair); if (L.bun) { s.rect(7, top - 1, 2, 3, hair); } if (kind === 'expert' && v % 4 === 3) s.rect(9, top - 1, 6, 1, C.skin); }
    if (L.phones) { s.hline(9, 14, top - 2, C.ink); s.rect(9, top + 1, 2, 3, C.ink); }
    if (L.bandana) { s.hline(9, 15, top, L.bandana); s.px(8, top + 1, L.bandana); s.px(7, top + 2, L.bandana); }   // L007 LSO1: the spy's bandana, its knot flying
    if (back) { s.rect(9, top - 1, 6, 5, hair); s.rect(10, top + 4, 4, 1, C.skinS); s.vline(12, top + 5, top + 9, L.coat[0]); s.px(11, top + 5, L.coat[0]); s.px(13, top + 5, L.coat[0]); if (L.phones) { s.hline(8, 15, top - 2, C.ink); s.rect(8, top + 1, 1, 3, C.ink); s.rect(15, top + 1, 1, 3, C.ink); } }   // seen from behind (L007, the narrator at the end): no face, the back of the head, the headset band
    if (L.mic && arms === 'hold') { s.rect(18, top + 3, 2, 3, C.dslate); s.px(18, top + 3, C.silver); }   // L007: the narrator's microphone in his hand
    return outline(s);
  });
}
export function dog({ f = 0, walk = false } = {}) {
  const fq = walk ? Math.floor(((f % 1) + 1) % 1 * 2) : 0;
  return cached(`dog${fq}`, () => {
    const s = spr(16, 12);
    s.rect(3, 4, 9, 4, C.sand); s.rect(3, 7, 9, 1, C.tan); s.rect(11, 1, 4, 4, C.sand); s.px(13, 2, C.ink); s.px(15, 3, C.ink); s.rect(11, 0, 2, 2, C.brown);
    s.line(3, 4, 1, 1, C.sand); const o = fq ? 1 : 0; for (const x of [4 + o, 6 - o, 9 + o, 11 - o]) s.vline(x, 8, 10, C.tan);
    return outline(s);
  });
}
export function pelican({ f = 0 } = {}) {
  const fq = Math.floor(((f % 1) + 1) % 1 * 2);
  return cached(`pel${fq}`, () => {
    const s = spr(44, 22);
    ell(s, 18, 12, 10, 5, C.uw); poly(s, [[8, 11], [1, 9], [2, 13]], C.silver);
    if (fq) poly(s, [[12, 10], [20, 0], [26, 1], [22, 10]], C.silver); else poly(s, [[12, 13], [20, 21], [26, 20], [22, 13]], C.silver);
    s.rect(26, 7, 4, 4, C.uw); ell(s, 30, 6, 3, 3, C.uw); s.px(31, 5, C.ink);
    poly(s, [[32, 6], [43, 8], [42, 9], [32, 8]], C.amber); poly(s, [[32, 8], [41, 9], [36, 14], [32, 11]], C.orange);   // the famous pouch
    return outline(s);
  });
}

// ———————————————— Backgrounds and props (pixel shots) ————————————————
export function sky(fb, y0, y1, ox = 0) {
  fb.gradV(0, y0, W, y1 - y0, [C.sky, C.sky, C.skyL, C.skyL, C.white]);
  for (const [cx, cy, r] of [[40, 24, 9], [170, 40, 12], [270, 18, 8]]) {
    const X = ((cx - ox * .2) % (W + 40) + W + 40) % (W + 40) - 20;
    ell(fb, X, y0 + cy, r * 1.6, r * .7, C.white); ell(fb, X + r, y0 + cy - 3, r, r * .6, C.white); fb.hline(X - r * 1.5, X + r * 1.8, y0 + cy + r * .5, C.silver);
  }
}
// warm wooden backdrop (desk, office wall)
export function woodBg(fb, y0 = 0, y1 = H) {
  fb.gradV(0, y0, W, y1 - y0, [C.dbrown, C.umber]);
  for (let y = y0; y < y1; y += 9) fb.hline(0, W, y, C.ink);
  for (let i = 0; i < 70; i++) fb.hline(hash(i, 1) * W, hash(i, 1) * W + 6 + hash(i, 2) * 20, y0 + hash(i, 3) * (y1 - y0), C.brown);
}
// a sheet of paper, slight shadow; lines = number of fake text lines
export function paper(fb, x, y, w, h, { lines = 8, col = C.sand, ink = C.steel, from = 26 } = {}) {
  fb.rect(x + 3, y + 3, w, h, C.ink); fb.rect(x, y, w, h, col); fb.hline(x, x + w - 1, y, C.uw);
  for (let i = 0; i < lines; i++) { const yy = y + from + i * 8; if (yy > y + h - 8) break; fb.hline(x + 10, x + w - 12 - hash(i, x) * 30, yy, ink); }
}
// round pigeon's-eye screen: frame + glass; draws inside with fn(cx, cy, r)
export function scope(fb, cx, cy, r, fn) {
  ell(fb, cx, cy, r + 6, r + 6, C.dslate); ell(fb, cx, cy, r + 3, r + 3, C.slate);
  const keep = fb.clip; fb.clip = [cx - r, cy - r, cx + r + 1, cy + r + 1];
  const m = spr(W, H); fn(m, cx, cy, r);
  for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) if (x * x + y * y <= r * r) { const c = m.get(cx + x, cy + y); fb.px(cx + x, cy + y, c === T ? C.night : c); }
  fb.clip = keep;
  for (let a = 0; a < 40; a++) fb.px(cx + Math.cos(a / 40 * 6.28) * (r * .55) - r * .3, cy + Math.sin(a / 40 * 6.28) * (r * .55) - r * .3, a < 8 ? C.uw : T);   // glint
}
// crosshair + target rings at (x, y)
export function target(fb, x, y, r, c = C.cer) {
  for (let k = r; k > 0; k -= Math.max(2, r / 3)) { for (let a = 0; a < 6.28; a += 1 / k) fb.px(x + Math.cos(a) * k, y + Math.sin(a) * k, c); }
  fb.rect(x - 1, y - 1, 3, 3, c);
}
// a ship seen from above / side (target on the pigeon's screen)
export function ship(fb, x, y, k = 1, c = C.slate) {
  poly(fb, [[x - 14 * k, y], [x + 12 * k, y], [x + 16 * k, y - 3 * k], [x - 16 * k, y - 3 * k]], c);
  fb.rect(x - 6 * k, y - 7 * k, 10 * k, 4 * k, c); fb.rect(x - 2 * k, y - 11 * k, 3 * k, 4 * k, c);
}
// aerial city photo, crossroads at (cx, cy); s = block size
export function cityMap(fb, x0, y0, w, h, cx, cy, s = 14) {
  fb.rect(x0, y0, w, h, C.tan);
  for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) {
    const gx = ((x - cx) % s + s) % s, gy = ((y - cy) % s + s) % s, road = gx < 3 || gy < 3;
    fb.px(x, y, road ? (Math.abs(x - cx) < 3 || Math.abs(y - cy) < 3 ? C.sand : C.silver) : hash(Math.floor((x - cx) / s), Math.floor((y - cy) / s)) > .7 ? C.green : bayer(x, y) < .3 ? C.clay : C.brown);
  }
}

// ———————————————— Hans (side view, facing right) — trotteur russe, robe bai brun, liste blanche, crinière et queue noires ————————————————
// 76×58 sprite, ground at y = 57, withers at y = 22 (35 px = 1,60 m au garrot, PPM 22), poll ~y 8 when alert (≈ 2,2 m). Long fine legs (black points),
// arched neck, long head. Always taps with the RIGHT foreleg (the near leg).
// pose: 'stand' | 'tap' (f 0..1 : the leg rises, hangs, strikes) | 'walk' (f) | 'nod' (f) | 'shake' (f) | 'rear' | 'graze' | 'cam' (head turned to the viewer)
// ears: 'up' | 'back' ; blink ; blinders (grandes œillères carrées) ; reins (longes tendues vers la gauche) ; tail: swish phase
const HB = C.brown, HS = C.dbrown, HD = C.umber, HL = C.tan, HM = C.ink, HN = C.night;
export function horse({ pose = 'stand', f = 0, ears = 'up', blink = false, blinders = false, reins = false, tail = 0 } = {}) {
  const fr = ((f % 1) + 1) % 1, q = Math.floor(fr * 8);
  return cached(`horse${pose}${['stand', 'rear', 'graze', 'cam'].includes(pose) ? 0 : q}${ears}${blink}${blinders}${reins}${Math.round(tail * 4)}`, () => {
    const s = spr(76, 58), G = 57, L = lerpN;
    const rear = pose === 'rear', lift = rear ? 8 : 0;
    const walk = pose === 'walk', ph = fr * Math.PI * 2, sw = k => walk ? Math.sin(ph + k) * 4 : 0;
    // —— skeleton points ——
    const wx = 45, wy = 22 - lift;                               // withers
    const by0 = 31, rot = rear ? .32 : 0, by = by0 - lift * .3;     // barrel centre height ; rearing tilts the body about the hind
    let px = 60, py = 8, drop = 0, side = 0;                     // poll
    if (pose === 'nod') drop = [0, 2, 5, 8, 8, 5, 2, 0][q];
    if (pose === 'shake') side = [0, 2, 3, 1, -1, -3, -2, 0][q];
    if (pose === 'tap') drop = 3;
    if (pose === 'graze') { px = 62; py = 37; }
    px += side; py += drop - lift * .6;
    // —— one leg: upper (forearm / gaskin), joint (knee / hock), cannon, fetlock, pastern, hoof ——
    const leg = (x0, y0, jx, jy, fx, far, hind) => {
      const up = far ? HD : HB, low = far ? HN : HM, hoof = far ? C.night : C.dslate;
      if (hind) { poly(s, [[x0 - 5, y0 - 4], [x0 + 4, y0 - 4], [jx + 1.5, jy], [jx - 2, jy - 1]], up); }       // gaskin, angled back to the hock
      else poly(s, [[x0 - 2.5, y0], [x0 + 2.5, y0], [jx + 1.5, jy], [jx - 1.5, jy]], up);                   // forearm
      const fy = G - 4;
      poly(s, [[jx - 1.5, jy], [jx + 1, jy], [fx + 1, fy], [fx - 1, fy]], low);                               // cannon (black)
      s.rect(Math.round(fx - 1), Math.round(fy), 3, 2, low);                                                     // fetlock
      s.rect(Math.round(fx), Math.round(fy + 2), 3, 2, hoof); s.px(Math.round(fx + 3), Math.round(fy + 3), hoof);   // hoof, a little forward
      if (!far) { s.px(Math.round(jx - 1), Math.round(jy), hind ? HS : HD); s.hline(Math.round(fx), Math.round(fx + 2), Math.round(fy + 2), C.steel); }
    };
    // far legs (darker): far hind, far fore
    leg(19, by + 4, 15 + sw(Math.PI) * .5, 45, 17 + sw(Math.PI), true, true);
    if (rear) { poly(s, [[47, 33], [51, 32], [56, 37], [53, 39]], HD); poly(s, [[53, 37], [56, 37], [52, 44], [50, 43]], HN); } else leg(47, by + 5, 47 + sw(0) * .5, 45, 47 + sw(0), true, false);
    // —— tail ——
    const tw = Math.sin(tail) * 2.5;
    poly(s, [[15, by - 7], [11, by - 6], [7 + tw * .3, by + 2], [6 + tw, by + 14], [8 + tw, by + 20], [10 + tw * .5, by + 10], [14, by - 2]], HM);
    for (const k of [0, 1]) s.line(10 - k + tw * .3, by + k * 4, 8 - k + tw, by + 14 + k * 3, HN);
    // —— body: rounded barrel, round hindquarters, deep chest ; light from above (tilted when rearing: rot about the hind) ——
    const R = (x, y) => { const c = Math.cos(rot), si = Math.sin(rot), dx = x - 18, dy = y - by0; return [18 + dx * c + dy * si, by0 - dx * si + dy * c]; };
    const shade = (x, y) => y < by - 7.5 ? HL : y > by + 5.5 ? HS : HB;
    poly(s, Array.from({ length: 28 }, (_, i) => { const a = i / 28 * Math.PI * 2; return R(32 + Math.cos(a) * 16, by0 + Math.sin(a) * 9); }), shade);   // barrel
    ell(s, 18, by - 1, 7.5, 8.5, (x, y, dx, dy) => dy < -6.5 ? HL : dy > 5 ? HS : HB);                         // hindquarters
    poly(s, Array.from({ length: 20 }, (_, i) => { const a = i / 20 * Math.PI * 2; return R(44 + Math.cos(a) * 7, by0 - 1 + Math.sin(a) * 8.5); }), (x, y) => x > 48 && y > by ? HS : HB);   // chest / shoulder
    s.line(16, by - 6, 21, by + 5, HS);                                                                           // stifle
    { const [a1, b1] = R(43, by0 - 6), [a2, b2] = R(47, by0 + 5); s.line(a1, b1, a2, b2, HS); }                  // shoulder line
    for (const x of [30, 33, 36]) { const [a1, b1] = R(x, by0 + 3); s.px(a1, b1, HS); }                         // ribs
    // —— neck: from withers / chest to the head, crest arched ——
    const tx = px - 3, ty = py + 8;                                                                               // throat
    poly(s, [[wx - 4, wy + 1], [wx + 1, wy - 2], [L(wx, px, .5), L(wy, py, .5) - 3], [px - 2, py + 1], [tx + 2, ty + 1], [wx + 8, by - 1], [wx + 6, by + 3]], (x, y) => x < wx + 3 && y < wy + 4 ? HL : HB);
    s.line(wx + 7, by - 1, tx + 1, ty + 1, HS); s.line(wx + 6, by, tx, ty + 2, HS);                               // under-neck shadow
    for (let k = 0; k <= 12; k++) { const x = L(wx - 4, px - 3, k / 12), y = L(wy, py + 1, k / 12) - Math.sin(k / 12 * Math.PI) * 3; s.rect(Math.round(x), Math.round(y), 2, 2 + (k % 3 === 0 ? 3 : 2), HM); }   // mane
    // —— head ——
    if (pose === 'cam') {   // turned to the viewer: both eyes, the blaze down the middle
      ell(s, px, py + 9, 5.5, 9, HB); ell(s, px, py + 16, 4.5, 3.5, HS); s.vline(px, py + 3, py + 15, C.uw); s.vline(px + 1, py + 5, py + 13, C.white);
      for (const e of [-3, 4]) { if (blink) s.hline(px + e - 1, px + e, py + 6, HD); else { s.rect(px + e - 1, py + 5, 2, 2, HM); s.px(px + e - 1, py + 5, C.uw); } }
      s.px(px - 2, py + 18, HM); s.px(px + 3, py + 18, HM); s.rect(px - 2, py - 1, 3, 3, HM);
      for (const e of [-1, 1]) poly(s, [[px + e * 2, py + 1], [px + e * 5, py - 6], [px + e * 5.5, py + 2]], HB);
    } else {
      const gz = pose === 'graze', mx = px + (gz ? 6 : 12), my = py + (gz ? 17 : 13);   // muzzle (grazing: the head hangs, muzzle in the grass)
      ell(s, px, py + 6, 4.5, 5, HB);                                                                             // jowl
      poly(s, [[px - 1, py], [px + 3, py], [mx + 1, my - 3], [mx + 1, my + 2], [mx - 2, my + 3], [px + 2, py + 10]], HB);
      poly(s, [[mx - 3, my - 3], [mx + 1, my - 3], [mx + 1, my + 2], [mx - 2, my + 3]], HS);                     // dark soft muzzle
      s.px(mx, my - 1, HM); s.hline(mx - 2, mx, my + 2, HD);                                                      // nostril, lips
      s.line(px - 3, py + 10, px + 3, py + 10, HS); s.px(px - 3, py + 9, HD);                                     // jaw
      s.line(px + 3, py, mx - 1, my - 4, C.uw); s.line(px + 4, py, mx, my - 4, C.white);                          // la liste blanche
      if (blink) s.hline(px, px + 2, py + 4, HD); else { s.rect(px, py + 3, 3, 2, HM); s.px(px + 1, py + 3, C.uw); s.hline(px - 1, px + 2, py + 2, HS); }   // big eye + brow
      if (ears === 'back') { poly(s, [[px - 1, py], [px - 9, py - 1], [px - 2, py + 2]], HB); s.line(px - 2, py, px - 7, py, HD); }
      else { poly(s, [[px - 2, py + 1], [px - 1, py - 6], [px + 1, py + 1]], HB); poly(s, [[px, py + 1], [px + 2, py - 5], [px + 3, py + 1]], HS); s.px(px - 1, py - 3, HD); }
      s.rect(px - 1, py, 3, 2, HM);                                                                               // forelock
      s.line(px - 2, py + 2, mx - 3, my - 1, HD); s.line(px - 2, py + 2, px - 2, py + 10, HD);                    // halter
      if (blinders) { s.rect(px - 3, py + 1, 7, 7, HM); s.hline(px - 3, px + 3, py + 1, C.dslate); s.vline(px + 3, py + 1, py + 7, C.dslate); }   // the big square blinkers
    }
    // —— near legs: near hind, then the RIGHT fore (the tapping one) ——
    leg(22, by + 5, 19 + sw(0) * .5, 46, 21 + sw(0), false, true);
    if (rear) { poly(s, [[49, 33], [54, 31], [60, 35], [57, 38]], HB); poly(s, [[57, 35], [60, 36], [57, 43], [54, 42]], HM); s.rect(53, 42, 3, 2, C.dslate); }
    else if (pose === 'tap') {
      const k = fr < .45 ? fr / .45 : fr < .6 ? 1 : 1 - (fr - .6) / .4, u = Math.sin(k * Math.PI / 2);
      const jx = 51 + u * 6, jy = 46 - u * 5;
      poly(s, [[48.5, by + 5], [53.5, by + 5], [jx + 1.5, jy], [jx - 1.5, jy]], HB);
      const fx = jx - u * 2, fy = G - 4 - u * 9; poly(s, [[jx - 1.5, jy], [jx + 1, jy], [fx + 1, fy], [fx - 1, fy]], HM);
      s.rect(Math.round(fx - 1), Math.round(fy), 3, 2, HM); s.rect(Math.round(fx - u), Math.round(fy + 2), 3, 2, C.dslate);
    } else leg(51, by + 5, 51 + sw(Math.PI) * .5, 46, 51 + sw(Math.PI), false, false);
    if (reins) { s.line(px - 2, py + 10, 71, py + 22, C.tan); s.line(px - 2, py + 11, 71, py + 23, C.brown); }   // longes tendues vers l'anneau du mur, devant lui
    return outline(s);
  });
}
const lerpN = (a, b, k) => a + (b - a) * k;

// ———————————————— Les émeus et la campagne australienne (dessins gardés de la référence d'avant) ————————————————
export function emu({ f = 0, head = 'up', hero = false, run = false, sit = false, wing = 0, back = false } = {}) {
  const fq = Math.floor(((f % 1) + 1) % 1 * 4);
  return cached(`emu${fq}${head}${hero}${run}${sit}${wing}${back}`, () => {
    const s = spr(46, 50), bx = 17, by = sit ? 34 : 25;
    if (!sit) for (const [lx, ph] of [[14, 0], [20, .5]]) {
      const a = Math.sin((fq / 4 + ph) * Math.PI * 2) * (run ? 6 : 2.5);
      const kx = lx + a * .4 + 2, ky = by + 13, fx = lx + a, fy = 46 - (run && a > 2 ? 2 : 0);
      s.line(lx, by + 5, kx, ky, C.steel); s.line(lx + 1, by + 5, kx + 1, ky, C.slate);
      s.line(kx, ky, fx, fy, C.steel); s.line(kx + 1, ky, fx + 1, fy, C.slate);
      s.hline(fx - 1, fx + 3, fy, C.slate);
    }
    for (let y = -8; y <= 9; y++) for (let x = -13; x <= 13; x++) {
      const e = (x * x) / 169 + (y * y) / 64, shag = y > 2 ? hash(x + 40, 7) * .45 : 0;
      if (e > 1 - shag) continue;
      let c = C.dbrown;
      if (y < -4 + hash(x, 3) * 2) c = C.brown;
      if ((x * 2 + y + 60) % 5 === 0) c = C.umber;
      if (y > 5 && hash(x, y) > .4) c = C.umber;
      s.px(bx + x, by + y, c);
    }
    if (wing) { for (let i = 0; i < 9; i++) s.rect(bx - 2 + i, by - 9 - i, 3, 2, i % 3 ? C.dbrown : C.umber); }
    const H = { up: [bx + 12, by - 19], mid: [bx + 16, by - 9], down: [bx + 19, by + 10] }[head];
    const [hx, hy] = H, nx = bx + 9, ny = by - 4;
    for (let i = 0; i <= 14; i++) { const t = i / 14, x = nx + (hx - nx) * t, y = ny + (hy - ny) * t;
      s.rect(x - 1, y - 1, 3, 3, C.slate); if (i % 3) s.px(x + 1, y, C.steel); }
    s.rect(hx - 2, hy - 2, 6, 4, C.slate); s.rect(hx - 1, hy - 3, 4, 1, C.dslate); s.px(hx - 2, hy - 2, C.dslate);
    if (back) { s.px(hx - 1, hy - 1, C.white); s.px(hx - 2, hy - 1, C.uk); s.hline(hx - 5, hx - 3, hy, C.tan); }   // looks back
    else { s.px(hx + 1, hy - 1, C.white); s.px(hx + 2, hy - 1, C.uk); s.hline(hx + 4, hx + 6, hy, C.tan); s.px(hx + 4, hy + 1, C.brown); }
    if (hero) { s.px(hx - 1, hy - 4, C.umber); s.px(hx - 2, hy - 5, C.umber); s.px(hx - 3, hy - 6, C.brown); s.px(hx - 1, hy - 5, C.brown); s.px(hx - 2, hy - 7, C.umber); }
    if (sit) { s.hline(bx - 6, bx + 8, by + 9, C.slate); }
    return outline(s);
  });
}
export function emuTop(fb, x, y, f, dir = 1) {
  ell(fb, x, y, 3, 2, (X, Y, dx, dy) => dy < 0 ? C.brown : C.dbrown);
  fb.px(x + 3 * dir, y - 1, C.slate); fb.px(x + 4 * dir, y - 2, C.slate); fb.px(x + 5 * dir, y - 2, C.tan);
  if (Math.floor(f * 8) % 2) { fb.px(x - 1, y + 3, C.slate); fb.px(x + 1, y + 2, C.slate); } else { fb.px(x - 1, y + 2, C.slate); fb.px(x + 1, y + 3, C.slate); }
}
export function bigEmu(fb, cx, cy, { blink = false, proud = false } = {}) {
  const s = cached(`big${blink}${proud}`, () => {
    const s = spr(110, 150), hx = 55, hy = 46;
    // neck: bluish skin with sparse dark feathers
    for (let y = hy + 12; y < 150; y++) { const w = 8 + (y - hy) * .1; for (let x = -w; x <= w; x++) {
      let c = x < -w * .4 ? C.dslate : x > w * .4 ? C.steel : C.slate;
      if (hash(x | 0, y) > (y > 100 ? .5 : .8)) c = y > 100 ? C.dbrown : C.umber; s.px(hx + x - (y - hy) * .12, y, c); } }
    // body shoulders at the bottom
    for (let y = 122; y < 150; y++) for (let x = -55; x <= 55; x++) { const e = (x * x) / 3025 + ((y - 150) ** 2) / 900;
      if (e > 1) continue; let c = (x * 2 + y) % 6 === 0 ? C.umber : y < 130 + hash(x, 1) * 4 ? C.brown : C.dbrown; s.px(hx + x, y, c); }
    // head: shaggy dark feathers
    for (let y = -24; y <= 22; y++) for (let x = -24; x <= 24; x++) {
      const e = (x * x) / 576 + (y * y) / 529, edge = hash(x + 99, y + 7) * .2;
      if (e > 1 - edge) continue;
      let c = C.umber; if ((x + y * 3 + 90) % 7 === 0) c = C.ink; if (y < -10 && hash(x, y) > .55) c = C.dbrown; if (x > 8 && y > -6) c = C.dslate;
      s.px(hx + x, hy + y, c);
    }
    // bluish face skin around the eye
    ell(s, hx - 2, hy - 1, 12, 9, C.slate); ell(s, hx - 4, hy - 3, 6, 4, C.steel);
    // the eye: big, amber-brown iris (emu eyes), pupil, highlight
    ell(s, hx - 3, hy - 2, 8, 8, C.uk);
    if (blink) { s.hline(hx - 10, hx + 4, hy - 2, C.dslate); s.hline(hx - 9, hx + 3, hy - 1, C.ink); }
    else { ell(s, hx - 3, hy - 2, 7, 7, C.clay); ell(s, hx - 3, hy - 2, 4, 4, C.ink); s.rect(hx - 6, hy - 6, 3, 3, C.white); s.px(hx, hy + 1, C.white);
      if (proud) s.hline(hx - 10, hx + 4, hy - 9, C.ink); }   // half-lid: unimpressed
    // beak: wide, flat, toward camera-right
    poly(s, [[hx + 6, hy + 6], [hx + 36, hy + 9], [hx + 38, hy + 13], [hx + 8, hy + 16]], C.tan);
    s.hline(hx + 8, hx + 36, hy + 12, C.brown); s.hline(hx + 9, hx + 30, hy + 7, C.sand); s.px(hx + 28, hy + 9, C.dbrown);
    // the rebel feather
    for (const [dx, h, c] of [[-6, 16, C.umber], [-2, 22, C.dbrown], [3, 14, C.umber]])
      for (let i = 0; i < h; i++) s.rect(hx + dx - i * .45 + Math.sin(i * .5) * 1.5, hy - 22 - i, 2, 1, i % 4 ? c : C.brown);
    return outline(s);
  });
  blitS(fb, s, cx - 55, cy - 46);
}
export function gun(fb, x, y, k = 1, { flash = 0 } = {}) {
  const s = cached('gun', () => {
    const s = spr(34, 12);
    s.rect(0, 5, 9, 3, C.dbrown); s.rect(0, 7, 4, 2, C.dbrown);            // stock
    s.rect(9, 4, 8, 4, C.dslate); s.rect(11, 8, 2, 3, C.ink);              // receiver + grip
    s.rect(17, 4, 12, 4, C.slate); for (let i = 18; i < 29; i += 2) s.px(i, 4, C.steel);   // finned shroud
    s.rect(29, 5, 5, 2, C.dslate);                                         // barrel
    s.rect(10, 1, 9, 3, C.dslate); s.hline(11, 17, 1, C.steel);            // flat drum magazine
    s.line(26, 8, 23, 11, C.ink); s.line(27, 8, 30, 11, C.ink);            // bipod
    return outline(s);
  });
  blitS(fb, s, x, y, k);
  if (flash) { const fx = x + 35 * k, fy = y + 6 * k;
    for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2 + flash; fb.rect(fx + Math.cos(a) * 3 * k, fy + Math.sin(a) * 2 * k, k, k, C.yellow); }
    fb.rect(fx - k, fy - k, 3 * k, 2 * k, C.amber); fb.rect(fx, fy - k, 2 * k, k, C.white); }
}
export function truck(fb, x, y, { f = 0, mg = false, flip = false, bounce = 0 } = {}) {
  const fq = Math.floor(((f % 1) + 1) % 1 * 2);
  const s = cached(`truck${fq}${mg}`, () => {
    const s = spr(70, 36);
    s.rect(2, 12, 40, 12, C.kh); s.rect(2, 12, 40, 2, C.khD); for (let i = 4; i < 42; i += 6) s.vline(i, 14, 23, C.khD);   // bed
    s.rect(2, 8, 2, 4, C.khD); s.rect(40, 8, 2, 4, C.khD); s.hline(2, 41, 8, C.khD);   // rails
    s.rect(42, 6, 13, 18, C.kh); s.rect(44, 8, 8, 6, C.skyL); s.px(45, 9, C.white); s.rect(42, 6, 13, 2, C.khD);   // cab + window
    s.rect(55, 13, 12, 11, C.kh); s.rect(55, 13, 12, 2, C.khD); for (let i = 57; i < 66; i += 2) s.vline(i, 16, 21, C.khK);   // bonnet + grille slats
    s.rect(66, 15, 2, 7, C.steel); s.rect(64, 13, 3, 3, C.yellow);   // radiator, lamp
    s.rect(0, 23, 69, 3, C.khK);                                     // chassis
    for (const wx of [12, 57]) { ell(s, wx, 27, 6, 6, C.ink); ell(s, wx, 27, 3, 3, C.steel);
      if (fq) { s.px(wx - 2, 27, C.ink); s.px(wx + 2, 27, C.ink); } else { s.px(wx, 25, C.ink); s.px(wx, 29, C.ink); } }
    if (mg) { const g = spr(34, 12); gun(g, 0, 0); for (let yy = 0; yy < 12; yy++) for (let xx = 0; xx < 34; xx++) { const c = g.d[yy * 34 + xx]; if (c !== T) s.px(10 + xx, yy - 2, c); } s.rect(24, 9, 2, 4, C.ink); }
    return outline(s);
  });
  blitS(fb, s, x, y + bounce, 1, flip);
}
export function crate(fb, x, y) {
  fb.rect(x, y, 26, 16, C.brown); fb.rect(x, y, 26, 2, C.tan); fb.rect(x + 1, y + 15, 25, 1, C.dbrown);
  for (const yy of [y + 5, y + 10]) fb.hline(x, x + 25, yy, C.dbrown);
  fb.rect(x + 8, y + 4, 10, 7, C.sand);
  for (let i = 0; i < 4; i++) { fb.rect(x + 9 + i * 2, y + 6, 1, 4, C.amber); fb.px(x + 9 + i * 2, y + 5, C.clay); }   // stencilled rounds
  for (let i = 0; i < 26; i++) { fb.px(x + i, y - 1, C.ink); fb.px(x + i, y + 16, C.ink); } fb.vline(x - 1, y, y + 15, C.ink); fb.vline(x + 26, y, y + 15, C.ink);
}
export function sun(fb, x, y, r, c = C.yellow) { ell(fb, x, y, r, r, c); ell(fb, x - r * .3, y - r * .3, r * .5, r * .5, C.white); }
export function wheat(fb, y0, y1, t = 0, ox = 0) {
  fb.gradV(0, y0, W, y1 - y0, [C.amber, C.tan, C.amber, C.clay]);
  for (let y = y0; y < y1; y += 3) { const depth = (y - y0) / (y1 - y0), step = 2 + Math.floor(depth * 3);
    for (let x = -4; x < W + 4; x += step) { const X = Math.round(x - ox * (.5 + depth) % step + Math.sin(t * 2 + x * .1 + y * .05) * (1 + depth));
      fb.px(X, y, C.yellow); if (depth > .3) { fb.px(X, y + 1, C.amber); fb.px(X + 1, y - 1, C.yellow); } if (depth > .6) fb.px(X, y + 2, C.clay); } }
}
export function earth(fb, y0, y1, ox = 0) {
  fb.gradV(0, y0, W, y1 - y0, [C.clay, C.rust, C.rust, C.dbrown]);
  for (let i = 0; i < 90; i++) { const x = ((hash(i, 1) * W * 2 - ox) % W + W) % W, y = y0 + hash(i, 2) * (y1 - y0); fb.px(x, y, hash(i, 3) > .5 ? C.tan : C.dbrown); }
}
export function gum(fb, x, y, h, f = 0) {
  fb.rect(x - 1, y - h, 3, h, C.silver); fb.vline(x - 1, y - h, y, C.steel); fb.line(x, y - h * .6, x + 6, y - h * .85, C.silver);
  for (const [dx, dy, r] of [[-6, -h, 7], [5, -h - 3, 8], [8, -h * .85, 6], [-2, -h - 8, 6]]) {
    ell(fb, x + dx + Math.sin(f + dx) * .6, y + dy, r, r * .7, (X, Y, ddx, ddy) => ddy < -r * .2 ? C.euc : bayer(X, Y) > .5 ? C.eucD : C.euc);
  }
}
export function farmhouse(fb, x, y) {
  fb.rect(x, y - 18, 36, 18, C.silver); for (let i = 0; i < 36; i += 3) fb.vline(x + i, y - 18, y - 1, C.steel);   // corrugated iron
  poly(fb, [[x - 4, y - 18], [x + 18, y - 30], [x + 40, y - 18]], C.steel); fb.hline(x - 4, x + 40, y - 18, C.slate);
  fb.rect(x + 6, y - 12, 7, 12, C.dbrown); fb.rect(x + 22, y - 13, 8, 6, C.navy); fb.px(x + 23, y - 12, C.skyL);
  fb.rect(x + 30, y - 34, 3, 6, C.rust);
}
export function fence(fb, y, ox = 0) {
  for (let x = -((ox % 14) + 14) % 14; x < W; x += 14) { fb.rect(x, y - 10, 2, 11, C.dbrown); }
  fb.hline(0, W, y - 8, C.brown); fb.hline(0, W, y - 4, C.brown);
}
// Australia (simplified outline) in lon/lat → fb via a projection {cx, cy, s}: s pixels per degree
const AUS = [[114, -22], [113.5, -26], [115, -34], [117.5, -35], [124, -33.5], [129, -31.5], [131.5, -31.5], [135.5, -34.8], [137.5, -33], [138.5, -35.5], [140.5, -38], [144, -38.5],
  [146.5, -39], [150, -37.5], [153, -31], [153.5, -28], [153, -25], [149, -21], [146, -18.5], [145.3, -15], [142.5, -10.7], [141.5, -13.5], [141.5, -17], [140, -17.5], [137, -16],
  [136.5, -12.5], [132.5, -11.5], [130, -13], [129.5, -15], [126, -14], [122, -17.5], [121, -19.5], [117, -20.7]];
const TAS = [[144.6, -40.7], [148.3, -40.9], [148, -43.2], [146, -43.6]];
export const CAMPION = [118.3, -31.1];
export function ausMap(fb, P) {
  const pr = ([lo, la]) => [P.cx + (lo - P.lo) * P.s, P.cy - (la - P.la) * P.s];
  for (const shape of [AUS, TAS]) {
    poly(fb, shape.map(p => { const [x, y] = pr(p); return [x + 2, y + 3]; }), C.navy);    // drop shadow on the sea
    poly(fb, shape.map(pr), (x, y) => bayer(x, y) < .15 ? C.clay : C.rust);
    for (let i = 0; i < shape.length; i++) { const [a, b] = [pr(shape[i]), pr(shape[(i + 1) % shape.length])]; fb.line(a[0], a[1], b[0], b[1], C.dbrown); }
  }
  // the wheatbelt in the south-west, golden
  poly(fb, [[116, -29], [119.5, -30], [119.5, -33.5], [117, -34], [116, -32]].map(pr), (x, y) => bayer(x, y) < .5 ? C.amber : C.yellow);
  return pr;
}
export function tank(fb, x, y, c) {   // generic tank silhouette, one colour
  poly(fb, [[x, y + 20], [x + 8, y + 30], [x + 62, y + 30], [x + 70, y + 20]], c);
  fb.rect(x + 10, y + 8, 46, 12, c); fb.rect(x + 22, y, 22, 9, c); fb.rect(x + 44, y + 3, 32, 3, c);
}
