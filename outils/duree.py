#!/usr/bin/env python3
"""duree.py : durée et part de style de chaque format, par chaîne (~/MyStudio/<chaîne>/formats.toml, Kev 2026-12-05).
    python3 outils/duree.py longue                       # étape 0 : tire la durée visée AU HASARD dans l'intervalle (+ mots à écrire en FR et en EN)
    python3 outils/duree.py --liste                      # les intervalles et les parts de style
    python3 outils/duree.py --verifier extrait F002-E1.mp4   # (ou un nombre de secondes) : OK, ou REFUS et code 1 : bornes strictes
Chaîne : --chaine <dossier> (défaut : nan_serieux). Formats : short, lso, extrait, longue, film.
"""
import os, random, subprocess, sys, tomllib

AGENCE = os.path.expanduser('~/MyStudio')
FORMATS = ('short', 'lso', 'extrait', 'longue', 'film')
mmss = lambda s: f'{int(s) // 60}:{int(round(s)) % 60:02d}'


def table(chaine='nan_serieux'):
    f = os.path.join(AGENCE, chaine, 'formats.toml')
    with open(f, 'rb') as h:
        t = tomllib.load(h)
    for k in FORMATS:
        assert t[k]['min'] < t[k]['max'], f'{f} : [{k}] min doit être sous max'
    return t


def langues(chaine='nan_serieux'):
    """The channel's active languages ([chaine] langues of formats.toml ; rule 63: the EN channel paused on 2026-12-14 → ["fr"])."""
    return table(chaine).get('chaine', {}).get('langues', ['fr', 'en'])


def intervalle(fmt, chaine='nan_serieux'):
    if fmt not in FORMATS:
        sys.exit(f'format inconnu : {fmt} (formats : {", ".join(FORMATS)})')
    t = table(chaine)[fmt]; return t['min'], t['max']


def style_min(fmt, chaine='nan_serieux'):
    return table(chaine)[fmt]['style_min']


def dans(fmt, secondes, chaine='nan_serieux'):
    a, b = intervalle(fmt, chaine)
    return a <= secondes <= b


def secondes(x):
    if os.path.exists(x):
        return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', x]).decode().strip())
    return float(x)


def tirer(fmt, chaine='nan_serieux'):
    """The target, at random in the interval, kept 5 % away from each bound (the voice never lands to the second)."""
    a, b = intervalle(fmt, chaine); m = (b - a) * .05
    return random.uniform(a + m, b - m)


if __name__ == '__main__':
    a = sys.argv[1:]; ch = 'nan_serieux'
    if '--chaine' in a:
        i = a.index('--chaine'); ch = a[i + 1]; del a[i:i + 2]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    if a[0] == '--liste':
        for k in FORMATS:
            lo, hi = intervalle(k, ch); print(f'{k:8} {mmss(lo)} à {mmss(hi)} · notre style ≥ {style_min(k, ch):.0%}')
    elif a[0] == '--verifier':
        fmt, x = a[1], a[2]; s = secondes(x); lo, hi = intervalle(fmt, ch)
        ok = lo <= s <= hi
        print(f"{'OK' if ok else 'REFUS'} : {x} dure {mmss(s)} ({s:.1f} s), {fmt} = {mmss(lo)} à {mmss(hi)} ({ch}/formats.toml)")
        sys.exit(0 if ok else 1)
    else:
        fmt = a[0]; s = tirer(fmt, ch); d = table(ch)['debit']; lo, hi = intervalle(fmt, ch)
        print(f'{fmt} : durée visée {mmss(s)} (intervalle {mmss(lo)} à {mmss(hi)}, {ch}/formats.toml)')
        print('  texte de la voix : ' + ', '.join(f'~{round(s / 60 * d[l])} mots en {l.upper()}' for l in langues(ch)) + ' (à noter dans ETAT.md : « Durée visée »)')   # the channel's own languages
