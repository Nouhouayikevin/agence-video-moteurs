#!/usr/bin/env python3
"""bandes_tout.py : les bandes à 0,2 s et la liste des sauts de TOUTES les vidéos d'un épisode (longue, extraits, LSO), sur cette machine.
    python3 ~/MyStudio/outils/bandes_tout.py <épisode> [<épisode EN> …] [long E1 … LSO2]
Sortie : <épisode>/07-revue-technique/bandes/<vidéo>/ (une bande par plan + sauts.txt), comme `outils/chaine.sh … controles` sur Google.
Les vidéos se cherchent dans l'épisode, puis dans le dossier de livrables de la machine (LIVRABLES, outils/livrer.py).
Les extraits ont leur propre découpage, refait depuis 05-rendu/film/ext.json : l'accroche, puis chaque plan du film coupé et décalé.
"""
if __name__ == '__main__' and {'-h', '--help'} & set(__import__('sys').argv[1:]): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import livrer   # away() : the machine's deliverables folder (LIVRABLES)

HERE = os.path.dirname(os.path.abspath(__file__))


def video(ep, rel):
    """The newest copy wins: an old delivered video left in its folder was checked instead of the new render (S008-S012, 2026-12-25)."""
    p = Path(rel); w = livrer.away(ep); c = [ep / rel, ep / p.name, ep / '09-export' / p.name] + ([w / rel] if w else [])
    if p.suffix == '.mp4' and p.parent.name == ep.name.split('-')[0]: c.append(ep / '06-son' / f'{p.parent.name}-v1.mp4')
    c = [f for f in c if f.exists()]
    return max(c, key=lambda f: f.stat().st_mtime) if c else None


def decoupage_extrait(ep, x, out):
    """The extract's own shot list (extract time) : the hook, then each shot of the film cut to the segments and shifted."""
    X = json.load(open(ep / '05-rendu' / 'film' / 'ext.json'))[x]; P = json.load(open(ep / '04-decoupage' / 'decoupage.json'))['plans']
    if 'seg' in X:   # paper extracts (extraits_papier.py): each segment says where it starts in the extract (o) and in the film (a)
        S = X['seg']; plans = []
        for q, fin in zip(S, [r['o'] for r in S[1:]] + [X['dur']]):
            for p in P:
                s, e = max(q['a'], p['debut']), min(q['a'] + fin - q['o'], p['fin'])
                if e - s > .2: plans.append(dict(plan=str(p['plan']), debut=round(q['o'] + s - q['a'], 3), fin=round(q['o'] + e - q['a'], 3)))
        f = out / f'decoupage-{x}.json'; f.write_text(json.dumps(dict(plans=plans, coupes=[q['debut'] for q in plans]))); return f
    plans = [dict(plan='accroche', debut=0.0, fin=X['hook']['d'])]; off = X['hook']['d']
    for a, b in X['segs']:
        for p in P:
            s, e = max(a, p['debut']), min(b, p['fin'])
            if e - s > .05: plans.append(dict(plan=str(p['plan']), debut=round(off + s - a, 3), fin=round(off + e - a, 3)))
        off += b - a
    cuts = json.load(open(ep / '05-rendu' / 'film' / 'cuts.json')) if (ep / '05-rendu' / 'film' / 'cuts.json').exists() else []
    co = [s[2] for s in X['hook'].get('scenes', []) if s[2] > 0]; off = X['hook']['d']   # a hook made of two scenes cuts on purpose
    for a, b in X['segs']:
        co += [round(off + t - a, 3) for t in cuts if a < t < b] + [round(off, 3)]; off += b - a
    f = out / f'decoupage-{x}.json'; f.write_text(json.dumps(dict(plans=plans, coupes=co))); return f


def decoupage_long(ep, out):
    """The film's shot list + the montage's own cuts inside a shot (05-rendu/film/cuts.json), so a real-clip change is not taken for a jump."""
    D = json.load(open(ep / '04-decoupage' / 'decoupage.json')); c = ep / '05-rendu' / 'film' / 'cuts.json'
    if not c.exists(): return ep / '04-decoupage' / 'decoupage.json'
    f = out / 'decoupage-long.json'; f.write_text(json.dumps(dict(plans=D['plans'], coupes=json.load(open(c))))); return f


def main():
    a = sys.argv[1:]; eps = [Path(x).resolve() for x in a if os.path.isdir(x)]; want = [x for x in a if not os.path.isdir(x)]
    if not eps: print(__doc__); sys.exit(0)
    for ep in eps:
        C, N = ep.name.split('-')[0], ep.name; R = ep / '07-revue-technique' / 'bandes'; R.mkdir(parents=True, exist_ok=True)
        todo = [('long', f'{C}/{N}.mp4', decoupage_long(ep, R))]
        X = json.load(open(ep / '05-rendu' / 'film' / 'ext.json')) if (ep / '05-rendu' / 'film' / 'ext.json').exists() else {}
        todo += [(x, f'{C}-Extraits/{x}/{C}-{x}.mp4', None) for x in X]
        todo += [(l.name, f'{C}-LSO/{l.name}/{C}-{l.name}.mp4', l / '04-decoupage' / 'decoupage.json') for l in sorted(ep.glob('LSO[0-9]')) if (l / '04-decoupage' / 'decoupage.json').exists()]
        for x, rel, dec in todo:
            if want and x not in want: continue
            m = video(ep, rel)
            if not m: print(f'{N} {x} : vidéo absente ({rel}, ni dans LIVRABLES)'); continue
            if dec is None: dec = decoupage_extrait(ep, x, R)
            r = subprocess.run([sys.executable, f'{HERE}/bandes.py', str(m), str(dec), str(R / x)], capture_output=True, text=True)
            print(f'{N} {x} :', ' · '.join(r.stdout.split('\n')[:2]).strip() or r.stderr.strip()[-200:])


if __name__ == '__main__':
    main()
