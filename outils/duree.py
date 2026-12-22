#!/usr/bin/env python3
"""duree.py : durée et part de style de chaque format, par chaîne (~/MyStudio/<chaîne>/formats.toml, Kev 2026-12-05).
    python3 outils/duree.py longue                       # étape 0 : le maximum et les mots qui vont avec (min = 0 : aucun minimum, la matière décide)
    python3 outils/duree.py --liste                      # les durées et les parts de style
    python3 outils/duree.py --verifier extrait F002-E1.mp4   # (ou un nombre de secondes) : OK, ou REFUS et code 1
Chaîne : --chaine <dossier> (défaut : nan_serieux). Formats : short, lso, extrait, longue, film.
"""
import os, subprocess, sys, tomllib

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
    """The channel's active languages ([chaine] langues of formats.toml ; the EN channel paused on 2026-12-14 → ["fr"])."""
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


def bornes(fmt, chaine='nan_serieux'):
    a, b = intervalle(fmt, chaine)
    return f'{mmss(a)} à {mmss(b)}' if a else f'{mmss(b)} au plus, sans minimum'


if __name__ == '__main__':
    a = sys.argv[1:]; ch = 'nan_serieux'
    if '--chaine' in a:
        i = a.index('--chaine'); ch = a[i + 1]; del a[i:i + 2]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    if a[0] == '--liste':
        for k in FORMATS:
            print(f'{k:8} {bornes(k, ch)} · notre style ≥ {style_min(k, ch):.0%}')
    elif a[0] == '--verifier':
        fmt, x = a[1], a[2]; s = secondes(x); ok = dans(fmt, s, ch)
        print(f"{'OK' if ok else 'REFUS'} : {x} dure {mmss(s)} ({s:.1f} s), {fmt} = {bornes(fmt, ch)} ({ch}/formats.toml)")
        sys.exit(0 if ok else 1)
    else:
        fmt = a[0]; hi = intervalle(fmt, ch)[1]; d = table(ch)['debit']
        print(f'{fmt} : {bornes(fmt, ch)} ; la matière décide ({ch}/formats.toml)')
        print('  au maximum : ' + ', '.join(f'~{round(hi / 60 * d[l])} mots en {l.upper()}' for l in langues(ch)) + ' (PRODUCTION.md, « La durée sert la qualité »)')
