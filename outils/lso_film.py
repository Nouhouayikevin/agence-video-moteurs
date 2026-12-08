"""Step 5 (common tool) for the LSO of an episode: builds LSOn/05-rendu/film from the long film's engine (05-rendu/film; EN: the FR one) + the short's own pieces.
Usage, from the LSO folder:  python3 ~/MyStudio/outils/lso_film.py      (called by outils/build_lso.sh)
Episode-specific edits of hd2d.js (long-film-only props hidden in 9:16): <episode>/lso_remplacements.json, a list of [old, new], each old found exactly once.
Copies the engine files (never decoupage.json / subs.json / ext.json, written by lso_decoupage.py and build.sh), inserts LSOn/05-rendu/plans3d.js
(the short's 3D shots, SH['1']…) into hd2d.js before render(), and writes main.js from lso_main.js (the episode's own if present, else outils/lso_main.js) + LSOn/05-rendu/textes.js.
"""
if __name__ == '__main__' and {'-h', '--help'} & set(__import__('sys').argv[1:]): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import json, os, shutil, sys
O = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, O); import episode
E = episode.trouve(); assert E['LSO'] == '1', f"{E['EP']} n'est pas un LSO"
L = E['CODE']; R = E['LONG']; SRC = f"{E['FR']}/05-rendu/film"; DST = f'{R}/{L}/05-rendu/film'
for f in (f'{SRC}/hd2d.js', f'{R}/{L}/05-rendu/plans3d.js', f'{R}/{L}/05-rendu/textes.js'): assert os.path.isfile(f), f'{f} absent'
os.makedirs(DST, exist_ok=True)
for f in ['art.js', 'decor-voxel.js', 'font.js', 'index.html', 'px.js', 'voxel.js']: shutil.copy(f'{SRC}/{f}', DST)
shutil.copytree(f'{SRC}/hd', f'{DST}/hd', dirs_exist_ok=True)
hd = open(f'{SRC}/hd2d.js').read(); k = '  function render(t, n, lt, sh, E) {'; assert hd.count(k) == 1
shots = open(f'{R}/{L}/05-rendu/plans3d.js').read()
hd = hd.replace("  for (const n of Object.keys(SH)) if (!n.startsWith('v')) HD_PLANS.add(n);\n", '')
RP = f"{E['FR']}/lso_remplacements.json"
for a, b in (json.load(open(RP)) if os.path.isfile(RP) else []):
    assert hd.count(a) >= 1, f'lso_remplacements.json : « {a} » absent de hd2d.js'; hd = hd.replace(a, b)
open(f'{DST}/hd2d.js', 'w').write(hd.replace(k, '  for (const n of Object.keys(SH)) delete SH[n];   // only this short\'s shots\n' + shots + "  for (const n of Object.keys(SH)) HD_PLANS.add(n);\n" + k))
m = open(f'{R}/lso_main.js' if os.path.isfile(f'{R}/lso_main.js') else f'{O}/lso_main.js').read().replace('/*NOM*/', L).replace('/*TEXTES*/', open(f'{R}/{L}/05-rendu/textes.js').read())
open(f'{DST}/main.js', 'w').write(m)
print(L, 'film prêt')
