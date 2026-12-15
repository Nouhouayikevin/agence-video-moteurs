#!/usr/bin/env python3
"""part_style.py : la part du temps à l'écran dans NOTRE style (voxel 3D, pixel art) face au vrai (Kev, 2026-12-05 : le voxel reste la DA ;
le vrai prouve, notre univers raconte). Minimum par format : style_min dans <chaîne>/formats.toml (60 % longue et shorts, 50 % film).
    python3 outils/part_style.py <dossier de l'épisode>              # la vidéo entière
    python3 outils/part_style.py <dossier de l'épisode> --extraits   # chaque extrait (05-rendu/film/ext.json ; l'accroche compte comme notre style)
Code 1 si une vidéo est sous son minimum (checklist de l'étape 7).
Lecture : 05-rendu/edl.json (feuille de montage, F002 et suivants) : plan voxel (X), plan en 3D au trait (T, RENDU.md §1 bis) et carte de chapitre = notre style ; vrai plein écran (V, K) = vrai ;
vrai posé DANS notre décor (B : écran d'un décor voxel ; S : la chambre pixel autour d'une vraie caméra) = moitié-moitié. Sans edl.json :
05-rendu/reels.json (couches de vrai : plein cadre = vrai, plus petit = moitié). Sans les deux : tout est à nous.
"""
if __name__ == '__main__' and {'-h', '--help'} & set(__import__('sys').argv[1:]): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import duree

POIDS = {'T': 1.0, 'X': 1.0, 'N': 1.0, 'B': .5, 'S': .5, 'V': 0.0, 'K': 0.0}   # share of OUR style in each kind of montage row


def morceaux(ep):
    """[(t0, t1, part of our style)] over the video, from its montage sheet."""
    e = os.path.join(ep, '05-rendu', 'edl.json')
    if os.path.exists(e):
        return [(r['t'], r['t'] + r['d'], 1.0 if r['r'].startswith("('C'") else POIDS.get(r['m'], .5)) for r in json.load(open(e))]
    r = os.path.join(ep, '05-rendu', 'reels.json')
    if os.path.exists(r):
        R = json.load(open(r)); L = (R.get('couches') or R.get('layers') or []) if isinstance(R, dict) else R
        return [(l['t'], l['t'] + l['d'], 0.0 if list(l.get('rect', [0, 0, 1920, 1080]))[2:] == [1920, 1080] else .5) for l in L]
    return []


def part(ep, fenetres=None):
    """Our share over the given windows of film time (default: the whole video). Time not covered by a real layer is ours."""
    M = morceaux(ep)
    if fenetres is None:
        D = json.load(open(os.path.join(ep, '04-decoupage', 'decoupage.json')))['duree_finale']; fenetres = [(0, D)]
    T = sum(b - a for a, b in fenetres); reel = 0.0
    for a, b in fenetres:
        for t0, t1, p in M:
            o = min(b, t1) - max(a, t0)
            if o > 0: reel += o * (1 - p)
    return 1 - reel / T if T else 1.0


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if not a: print(__doc__); sys.exit(0)
    ep = os.path.abspath(a[0]); p = ep.split(os.sep); ch = p[p.index('episodes') - 2] if 'episodes' in p else 'nan_serieux'
    code = os.path.basename(ep).split('-')[0]; bad = 0
    if '--extraits' in sys.argv:
        X = json.load(open(os.path.join(ep, '05-rendu', 'film', 'ext.json')))
        for k, x in X.items():
            v = 1 - (1 - part(ep, x['segs'])) * sum(b - a for a, b in x['segs']) / x['dur']   # the hook (3D) counts as ours
            m = duree.style_min('extrait', ch); ok = v >= m; bad += not ok
            print(f"{k} : notre style {v:.0%} (minimum {m:.0%}) {'OK' if ok else 'SOUS LE MINIMUM'}")
    else:
        fmt = {'L': 'longue', 'F': 'film', 'S': 'short'}[code[0]]; v = part(ep); m = duree.style_min(fmt, ch); ok = v >= m; bad += not ok
        print(f"{os.path.basename(ep)} ({fmt}) : notre style {v:.0%} (minimum {m:.0%}) {'OK' if ok else 'SOUS LE MINIMUM'}")
    sys.exit(1 if bad else 0)
