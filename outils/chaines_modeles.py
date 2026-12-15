#!/usr/bin/env python3
"""Remeasures a channel's model channels (MEMOIRE P4, VEILLE.md §3 bis) with yt-dlp, slowly, and says what changed since last time.

    python3 outils/chaines_modeles.py <channel folder>      # e.g. nan_serieux : reads the URLs of <channel>/veille/COMPTES.md
    python3 outils/chaines_modeles.py --test                # self-check, no network

Per channel: subscribers, long videos (count, median, last 10, records, the « envol » = first video ≥ 10× the median of
its 10 previous ones, at least 50 000 views), rhythm (dates of the newest and of the 10th newest), shorts (count + a sample
of 12 read one by one: views and dates). Writes <channel>/veille/brut/<date>/chaines.json, then prints a table and, against
the previous chaines.json found in brut/, the subscribers gained and every new video above 3× its channel's median
(the subjects to study first). Public pages only, no account, no cookies. YouTube blocks fast readers (« not a bot »):
one detailed read every 8 s, and a block waits 5 min (12 tries) instead of failing. ~3 min per channel.
"""
import sys
if __name__ == '__main__' and {'-h', '--help'} & set(sys.argv[1:]): print(__doc__); raise SystemExit   # help anywhere, nothing run
import datetime as dt, json, re, statistics as st, subprocess, time
from pathlib import Path

Y = str(Path.home() / '.local' / 'bin' / 'yt-dlp')
URL = re.compile(r'^(https://www\.youtube\.com/\S+)\s*#\s*(.+)$', re.M)


def urls(comptes):
    return [(u.rstrip('/'), n.strip()) for u, n in URL.findall(Path(comptes).read_text())]


def flat(url, lang='fr'):
    r = subprocess.run([Y, '--flat-playlist', '-J', '--extractor-args', f'youtube:lang={lang}', url], capture_output=True, text=True, timeout=900)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else {}


def info(url, essai=0):
    time.sleep(8)
    r = subprocess.run([Y, '--skip-download', '--no-warnings', '-J', url], capture_output=True, text=True, timeout=180)
    if r.returncode:
        if 'not a bot' in r.stderr:
            if essai >= 12: raise SystemExit('YouTube bloque toujours après 1 h : relancer plus tard (le fichier garde ce qui est fait)')
            print('  YouTube bloque, attente 5 min', flush=True); time.sleep(300); return info(url, essai + 1)
        return {}
    d = json.loads(r.stdout)
    return {k: d.get(k) for k in ('view_count', 'upload_date', 'title', 'language', 'channel_follower_count')}


def longues(E):
    """E: flat entries, oldest first, with view_count."""
    v = [e['view_count'] for e in E]
    if not v: return {'n': 0}
    med = int(st.median(v))
    out = {'n': len(v), 'mediane': med, '10_dernieres_mediane': int(st.median(v[-10:])),
           'records': [{'rang': i + 1, 'vues': v[i], 'titre': E[i].get('title'), 'id': E[i]['id']} for i in sorted(range(len(v)), key=lambda i: -v[i])[:5]],
           'videos': {E[i]['id']: [v[i], E[i].get('title')] for i in range(len(v))}}
    env = next((i for i in range(3, len(v)) if v[i] >= 50_000 and v[i] >= 10 * max(st.median(v[max(0, i - 10):i]), 1)), None)
    if env is not None:
        out['envol'] = {'rang': env + 1, 'vues': v[env], 'titre': E[env].get('title'), 'id': E[env]['id'], 'mediane_avant': int(st.median(v[max(0, env - 10):env]))}
    return out


def mesure(url, nom):
    d = flat(url + '/videos')
    E = [e for e in d.get('entries', []) if e.get('view_count') is not None][::-1]
    L = longues(E)
    for k, i in (('derniere', -1), ('il_y_a_10', -11), ('premiere', 0)):
        if len(E) >= abs(i) + (0 if i < 0 else 1): L[k] = info(f"https://www.youtube.com/watch?v={E[i]['id']}").get('upload_date')
    if L.get('envol'): L['envol']['date'] = info(f"https://www.youtube.com/watch?v={L['envol']['id']}").get('upload_date')
    S = flat(url + '/shorts').get('entries', [])
    sh = {'n': len(S)}
    if S:
        idx = sorted(set(list(range(min(6, len(S)))) + [int(i * (len(S) - 1) / 5) for i in range(6)]))
        sh['echantillon'] = [dict(info(S[i]['url']), rang_depuis_recent=i + 1) for i in idx]
    abo = d.get('channel_follower_count') or next((x.get('channel_follower_count') for x in sh.get('echantillon', []) if x.get('channel_follower_count')), None)
    return {'url': url, 'chaine': nom, 'abonnes': abo, 'longues': L, 'shorts': sh}


def f(x): return '-' if not x else f'{x / 1e6:.1f} M' if x >= 1e6 else f'{x / 1e3:.0f} k'


def compare(R, avant):
    A = {r['url']: r for r in avant}
    print('\nDepuis la dernière mesure :')
    for r in R:
        a = A.get(r['url'])
        if not a: print(f"  {r['chaine']} : nouvelle dans la liste"); continue
        gain = (r['abonnes'] or 0) - (a['abonnes'] or 0)
        old = (a['longues'] or {}).get('videos')   # the first file (2026-12-14) has no video list: no « new » then
        new = [] if old is None else [(v, t) for i, (v, t) in (r['longues'].get('videos') or {}).items() if i not in old and v >= 3 * max(r['longues'].get('mediane', 0), 1)]
        print(f"  {r['chaine']} : abonnés {'+' if gain >= 0 else ''}{f(abs(gain)) if gain else '0'}" + ''.join(f"\n    à étudier : « {t} » {f(v)} (≥ 3× sa médiane)" for v, t in new))


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if '--test' in sys.argv: return test()
    if not a: print(__doc__); return
    ch = Path(a[0]); comptes = ch / 'veille' / 'COMPTES.md'
    if not comptes.exists(): raise SystemExit(f'{comptes} absent')
    U = urls(comptes)
    if not U: raise SystemExit(f'{comptes} : aucune adresse « https://www.youtube.com/…  # nom » (VEILLE.md §3 bis)')
    out = ch / 'veille' / 'brut' / dt.date.today().isoformat() / 'chaines.json'; out.parent.mkdir(parents=True, exist_ok=True)
    avant = sorted(p for p in (ch / 'veille' / 'brut').glob('*/chaines.json') if p != out)
    R = json.loads(out.read_text()) if out.exists() else []
    fait = {r['url'] for r in R}
    for k, (u, n) in enumerate(U, 1):
        if u in fait: continue
        print(f'{k}/{len(U)} {n}', flush=True)
        R.append(mesure(u, n)); out.write_text(json.dumps(R, ensure_ascii=False, indent=1))
    print(f"\n{'chaîne':<24} {'abonnés':>8} {'longues':>8} {'médiane':>8} {'10 dern.':>8} {'shorts':>7}")
    for r in R:
        L = r['longues']; print(f"{r['chaine'][:24]:<24} {f(r['abonnes']):>8} {L.get('n', 0):>8} {f(L.get('mediane')):>8} {f(L.get('10_dernieres_mediane')):>8} {r['shorts']['n']:>7}")
    if avant: compare(R, json.loads(avant[-1].read_text()))
    print(f'\n(gardé : {out})')


def test():
    import tempfile
    p = Path(tempfile.mkdtemp()) / 'COMPTES.md'
    p.write_text('x\n```\nhttps://www.youtube.com/@abc  # Abc\nhttps://www.youtube.com/channel/UC1/  # Chaîne Un\n```\n')
    assert urls(p) == [('https://www.youtube.com/@abc', 'Abc'), ('https://www.youtube.com/channel/UC1', 'Chaîne Un')], urls(p)
    E = [{'id': str(i), 'view_count': 1000, 'title': 't'} for i in range(12)] + [{'id': 'X', 'view_count': 90_000, 'title': 'envol'}]
    L = longues(E); assert L['envol']['id'] == 'X' and L['mediane'] == 1000 and L['records'][0]['id'] == 'X', L
    print('chaines_modeles.py --test : OK')


if __name__ == '__main__':
    main()
