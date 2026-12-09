// Ciel physique (choix de Kev, 2026-12-08, essai « shaders », version 4) : vrais nuages en volume, ciel et lointain calculés
// (Takram three-clouds / three-atmosphere, MIT), lumière du soleil et du ciel physiques, ombre dans les coins entre les cubes (N8AO, CC0).
// Aucun flou (RENDU.md §3 ter). Les bibliothèques et leurs textures sont posées dans le film par outils/shaders.sh (jamais recopiées à la main).
// Mode d'emploi, dans le hd2d.js d'un épisode, après avoir créé la scène, la caméra, le soleil et la lumière d'ambiance :
//   import { cielPhysique } from './hd/ciel.js';
//   scene.remove(skyMesh); scene.fog = null; nuagesVoxel.forEach(c => c.visible = false);   // le ciel physique les remplace
//   const ciel = await cielPhysique(renderer, scene, camera, W, H, { sun, hemi });          // puis, à chaque image : ciel.render();
// Réglages (o) : exposure 5, coverage .34 (part du ciel couverte), fill .3 (notre lumière d'ambiance gardée en appoint, pour les personnages plats),
// passes 2 (calculs par image : plus = nuages moins granuleux, plus lent), ao true, lat/lon (où est le soleil : Paris par défaut), quality 'ultra'.
import * as THREE from 'three';

export async function cielPhysique(renderer, scene, camera, W, H, o = {}) {
  const { sun, hemi, fill = .3, exposure = 5, coverage = .34, passes = 2, ao = true, lat = 48.85, lon = 2.35, quality = 'ultra', bloom = .4, assets = './hd/ciel-assets/' } = o;
  if (!sun) throw new Error('cielPhysique : il faut le soleil de la scène (o.sun, une DirectionalLight) : sa direction et ses ombres sont reprises');
  let L;
  try { L = await import('./libs.js'); }
  catch (e) { throw new Error(`cielPhysique : hd/libs.js absent ou illisible (lancer « bash ~/MyStudio/outils/shaders.sh <dossier du film> ») : ${e.message}`); }
  const { PP, ATM, CLOUDS, GEO } = L;
  scene.background = null; const tm0 = renderer.toneMapping, te0 = renderer.toneMappingExposure; renderer.toneMapping = THREE.NoToneMapping; renderer.toneMappingExposure = exposure;   // restored below: preparing must not change the other sets (L008: burnt frames)

  const comp = new PP.EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType });
  comp.addPass(new PP.RenderPass(scene, camera));
  if (ao) {   // ombre dans les coins (mesuré : ne coûte rien de plus)
    const p = new L.N8AOPostPass(scene, camera, W, H);
    Object.assign(p.configuration, { aoRadius: .5, distanceFalloff: .4, intensity: 3, aoSamples: 32, denoiseSamples: 8, denoiseRadius: 6, gammaCorrection: false, color: new THREE.Color('#0a0a14') });
    comp.addPass(p);
  }

  const w2e = new THREE.Matrix4();   // le monde (mètres, y en haut) posé sur la Terre, pour que soleil et nuages soient à la bonne place
  GEO.Ellipsoid.WGS84.getNorthUpEastFrame(new GEO.Geodetic(GEO.radians(lon), GEO.radians(lat), 60).toECEF(), w2e);
  const cl = new CLOUDS.CloudsEffect(camera);
  cl.qualityPreset = quality; cl.coverage = coverage; cl.temporalUpscale = false;
  const ap = new ATM.AerialPerspectiveEffect(camera, { sky: true });
  const link = () => { ap.overlay = cl.atmosphereOverlay; ap.shadow = cl.atmosphereShadow; ap.shadowLength = cl.atmosphereShadowLength; };
  link(); cl.events.addEventListener('change', link);
  cl.worldToECEFMatrix.copy(w2e); ap.worldToECEFMatrix.copy(w2e);

  const tl = new THREE.TextureLoader(), rep = tx => { tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.colorSpace = THREE.NoColorSpace; tx.minFilter = THREE.LinearMipMapLinearFilter; tx.magFilter = THREE.LinearFilter; return tx; };
  const d3 = (f, n) => new Promise((ok, ko) => new GEO.DataTextureLoader(THREE.Data3DTexture, GEO.parseUint8Array, { width: n, height: n, depth: n, format: THREE.RedFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, wrapR: THREE.RepeatWrapping, colorSpace: THREE.NoColorSpace }).load(assets + f, ok, undefined, () => ko(new Error(`cielPhysique : ${assets}${f} absent (outils/shaders.sh)`))));
  const [lw, tb, sh, sd, stbn] = await Promise.all([tl.loadAsync(assets + 'local_weather.png').then(rep), tl.loadAsync(assets + 'turbulence.png').then(rep),
    d3('shape.bin', CLOUDS.CLOUD_SHAPE_TEXTURE_SIZE), d3('shape_detail.bin', CLOUDS.CLOUD_SHAPE_DETAIL_TEXTURE_SIZE), new GEO.STBNLoader().loadAsync(assets + 'stbn.bin')]);
  Object.assign(cl, { localWeatherTexture: lw, turbulenceTexture: tb, shapeTexture: sh, shapeDetailTexture: sd, stbnTexture: stbn });
  const gen = new ATM.PrecomputedTexturesGenerator(renderer); await gen.update();
  Object.assign(ap, gen.textures); Object.assign(cl, gen.textures);

  // la lumière du soleil et du ciel calculées par l'atmosphère ; notre soleil est éteint, notre ambiance reste en appoint
  const sl = new ATM.SunDirectionalLight({ distance: sun.position.distanceTo(sun.target.position) || 40 });
  sl.castShadow = sun.castShadow; sl.shadow.mapSize.copy(sun.shadow.mapSize); sl.shadow.bias = sun.shadow.bias; sl.shadow.normalBias = sun.shadow.normalBias;
  const sc = sun.shadow.camera; Object.assign(sl.shadow.camera, { left: sc.left, right: sc.right, top: sc.top, bottom: sc.bottom, near: sc.near, far: sc.far });
  sl.target.position.copy(sun.target.position); scene.add(sl, sl.target);
  const sky = new ATM.SkyLightProbe(); scene.add(sky);
  sl.transmittanceTexture = gen.textures.transmittanceTexture; sky.irradianceTexture = gen.textures.irradianceTexture;
  for (const x of [sl, sky]) x.worldToECEFMatrix.copy(w2e);
  sun.visible = false; if (hemi) hemi.intensity = fill;

  const setSun = dirWorld => {   // direction du soleil dans le monde (vers le soleil) ; par défaut celle de notre soleil
    const e = dirWorld.clone().normalize().transformDirection(w2e);
    for (const x of [cl, ap, sl, sky]) x.sunDirection.copy(e);
    sl.update(); sky.update();
  };
  setSun(sun.position.clone().sub(sun.target.position));

  comp.addPass(new PP.EffectPass(camera, cl, ap));
  comp.addPass(new PP.EffectPass(camera, new PP.BloomEffect({ intensity: bloom, luminanceThreshold: .88 }), new PP.ToneMappingEffect({ mode: PP.ToneMappingMode.ACES_FILMIC })));
  comp.setSize(W, H);
  renderer.toneMapping = tm0; renderer.toneMappingExposure = te0;
  return { composer: comp, clouds: cl, aerial: ap, sunLight: sl, skyLight: sky, setSun, render: () => { for (let i = 0; i < passes; i++) comp.render(); renderer.setRenderTarget(null); renderer.autoClear = true; } };   // hand the screen back: else the next non-sky set draws into the composer's buffer (frozen, burnt frames ; L008, 2026-12-08)
}
