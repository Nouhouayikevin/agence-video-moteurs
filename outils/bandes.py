#!/usr/bin/env python3
"""Bandes à 0,2 s (PRODUCTION étape 7, checklist « IMAGE ») : une image par plan, 5 images par seconde côte à côte, et la liste des sauts.

Usage :  python3 ~/MyStudio/outils/bandes.py <vidéo.mp4> <decoupage.json | -> <dossier de sortie>
  avec un découpage : une image par plan (16:9 : 6 colonnes de 320 px ; 9:16 : 8 colonnes de 200 px) ;
  avec « - » (extraits, sans découpage à eux) : une image par tranche de 10 s (10 colonnes de 160 px).
  sauts.txt (2026-12-05) : chaque changement brusque d'image (score de scène ffmpeg > 0,3). Avec un découpage, ceux qui tombent à une coupe
  entre deux plans sont normaux et retirés : il reste les SAUTS DANS UN PLAN (un objet qui disparaît, une caméra qui bondit, une image noire) ;
  sans découpage, la liste donne tous les changements, à comparer aux coupes voulues.
"""
if __import__('sys').argv[1:2] in (['-h'], ['--help']): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import json, os, re, subprocess, sys

mp4, dec, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', mp4],
                               capture_output=True, text=True, check=True).stdout.split(',')[:2])
ff = lambda a, b, vf, name: subprocess.run(['ffmpeg', '-hwaccel', 'auto', '-threads', '2', '-nostdin', '-v', 'error', '-y', '-ss', f'{a:.2f}', '-t', f'{b - a:.2f}', '-i', mp4, '-vf', vf,
                                             '-frames:v', '1', name], check=True)


def changes(seuil=.3):
    """Times of the abrupt picture changes (ffmpeg scene score)."""
    r = subprocess.run(['ffmpeg', '-hwaccel', 'auto', '-threads', '2', '-nostdin', '-i', mp4, '-vf', f"scale=320:-2,select='gt(scene,{seuil})',showinfo", '-an', '-f', 'null', '-'], capture_output=True, text=True)
    return [float(t) for t in re.findall(r'pts_time:([0-9.]+)', r.stderr)]


P = []
if dec == '-':
    subprocess.run(['ffmpeg', '-hwaccel', 'auto', '-threads', '2', '-nostdin', '-v', 'error', '-y', '-i', mp4, '-vf', 'fps=5,scale=160:-1,tile=10x5', f'{out}/%02d.jpg'], check=True)
    print(len(os.listdir(out)), 'bandes')
else:
    D = json.load(open(dec)); P = D['plans'] if isinstance(D, dict) else D
    cols, cw = (6, 320) if w > h else (8, 200)
    for i, p in enumerate(P):
        a, b = p['debut'], p['fin']; rows = (int((b - a) / .2) + cols) // cols
        ff(a, b, f'fps=5:start_time=0,scale={cw}:-1,tile={cols}x{rows}', f"{out}/{i:03d}_{p['plan']}.jpg")   # start_time=0: fast seeking decodes from the keyframe before, those frames get negative times and fps kept them (bands ~3 s off, L007 2026-12-07) ; a trim filter lost frames on some shots
    print(len(P), 'bandes')
coupes = [p['debut'] for p in P[1:]] + (D.get('coupes', []) if dec != '-' and isinstance(D, dict) else [])   # + the montage's own cuts inside a shot (F002 and after : 05-rendu/film/cuts.json, outils/bandes_tout.py)
sauts = [t for t in changes() if not any(abs(t - c) < .15 for c in coupes)]
plan = lambda t: next((p['plan'] for p in P if p['debut'] <= t < p['fin']), '?')
with open(f'{out}/sauts.txt', 'w') as f:
    f.write(('Sauts DANS un plan (les coupes entre plans sont retirées) : à regarder sur la bande du plan.\n' if P else 'Changements brusques d\'image (pas de découpage : comparer aux coupes voulues).\n')
            + ''.join(f'{int(t // 60)}:{t % 60:05.2f}' + (f'  plan {plan(t)}' if P else '') + '\n' for t in sauts) + ('(aucun)\n' if not sauts else ''))
print(len(sauts), 'sauts' + (' dans un plan' if P else ''), f'→ {out}/sauts.txt')
