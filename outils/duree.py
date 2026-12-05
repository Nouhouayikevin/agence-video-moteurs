#!/usr/bin/env python3
"""duree.py : les durées des vidéos de l'agence (~/agence-video/durees.toml, Kev 2026-12-05).
    python3 outils/duree.py longue              # étape 0 : tire la durée visée AU HASARD dans l'intervalle (+ mots à écrire en FR et en EN)
    python3 outils/duree.py --liste             # les intervalles
    python3 outils/duree.py --verifier extrait F002-E1.mp4   # (ou un nombre de secondes) : OK, ou REFUS et code 1 : bornes strictes
Formats : short, lso, extrait, longue, film.
"""
import os, random, subprocess, sys, tomllib

FICHIER = os.path.expanduser('~/agence-video/durees.toml')
FORMATS = ('short', 'lso', 'extrait', 'longue', 'film')
mmss = lambda s: f'{int(s) // 60}:{int(round(s)) % 60:02d}'


def table():
    with open(FICHIER, 'rb') as f:
        t = tomllib.load(f)
    for k in FORMATS:
        assert t[k]['min'] < t[k]['max'], f'{FICHIER} : [{k}] min doit être sous max'
    return t


def intervalle(fmt):
    t = table()
    if fmt not in FORMATS:
        sys.exit(f'format inconnu : {fmt} (formats : {", ".join(FORMATS)})')
    return t[fmt]['min'], t[fmt]['max']


def dans(fmt, secondes):
    a, b = intervalle(fmt)
    return a <= secondes <= b


def secondes(x):
    if os.path.exists(x):
        return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', x]).decode().strip())
    return float(x)


def tirer(fmt):
    """The target, at random in the interval, kept 5 % away from each bound (the voice never lands to the second)."""
    a, b = intervalle(fmt); m = (b - a) * .05
    return random.uniform(a + m, b - m)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    if a[0] == '--liste':
        for k in FORMATS:
            lo, hi = intervalle(k); print(f'{k:8} {mmss(lo)} à {mmss(hi)}')
    elif a[0] == '--verifier':
        fmt, x = a[1], a[2]; s = secondes(x); lo, hi = intervalle(fmt)
        ok = lo <= s <= hi
        print(f"{'OK' if ok else 'REFUS'} : {x} dure {mmss(s)} ({s:.1f} s), {fmt} = {mmss(lo)} à {mmss(hi)}")
        sys.exit(0 if ok else 1)
    else:
        fmt = a[0]; s = tirer(fmt); d = table()['debit']
        print(f'{fmt} : durée visée {mmss(s)} (intervalle {mmss(intervalle(fmt)[0])} à {mmss(intervalle(fmt)[1])})')
        print(f'  texte de la voix : ~{round(s / 60 * d["fr"])} mots en FR, ~{round(s / 60 * d["en"])} en EN (à noter dans ETAT.md : « Durée visée »)')
