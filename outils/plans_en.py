"""Step 4 (common tool) for the EN LSO of an episode: writes LSOn/04-decoupage/plans.py from the FR one (same shots, same events, same 3D and texts),
each marker (sentence, word) moved to the EN sentence at the same relative place in it.
Usage, from the EN LSO folder:  python3 ~/MyStudio/outils/plans_en.py [--carte 26=25.8,27=26 …]
  --carte FR=EN : when the EN script has a different number of sentences, where each FR sentence goes (EN sentence, and its fraction after the dot:
  25.8 = sentence 25 at 80 % of its words) ; FR sentences after a mapped one follow with the same offset. Without it, both scripts must have as many sentences.
Reads both scripts (« ## Le texte » / « ## The text »), the same sentence split as outils/lso_decoupage.py. --test : a self-check.
"""
import os, re, sys, unicodedata, importlib.util
if __name__ == '__main__' and {'-h', '--help'} & set(sys.argv[1:]): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
norm = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())


def sentences(path):
    src = open(path, encoding='utf-8').read()
    body = src.split(next(k for k in ('## Le texte', '## The text', '## Text') if k in src))[1].split('\n## ')[0]
    S = []
    for line in body.splitlines()[1:]:
        line = line.strip()
        if line and not line.startswith(('#', '(')): S += [x for x in re.split(r'(?<=[.?!…»"])\s+(?=[A-ZÀÂÉÈÊÎÔÙÅ0-9«"])', line) if x]
    return S


def mover(FR, EN, carte):
    """Returns f((p, k)) → (p_en, k_en): FR marker → EN marker (k_en an int word index)."""
    if not carte: assert len(FR) == len(EN), f'{len(FR)} phrases FR, {len(EN)} EN : il faut --carte'
    pts = sorted(carte.items())
    def place(p):   # FR sentence p → (EN sentence, fraction at which the FR sentence starts in it)
        base = [(a, b) for a, b in pts if a <= p]
        if not base: return p, 0.0
        a, b = base[-1]; e = int(b); f = round(b - e, 3)
        return (e, f) if a == p else (e + p - a, 0.0)
    def word(p, k):   # FR word index of marker (p, k)
        w = FR[p - 1].split()
        if k == 0: return 0, len(w)
        if isinstance(k, str): i = next((i for i, x in enumerate(w) if norm(k) in norm(x)), None); assert i is not None, f'« {k} » absent de la phrase FR {p}'; return i, len(w)
        return min(k, len(w) - 1), len(w)
    def f(m):
        p, k = m; e, f0 = place(p); i, n = word(p, k); ne = len(EN[e - 1].split())
        share = f0 + (1 - f0) * i / max(1, n) if f0 else i / max(1, n)
        return (e, min(ne - 1, int(share * ne + .5)) if share else 0)
    return f


def main():
    import episode
    e = episode.trouve(); assert e['LSO'] == '1' and e['LANGUE'] == 'en', f"{e['EP']} n'est pas un LSO anglais"
    fr = e['EP'].replace('/en/episodes/', '/fr/episodes/')
    carte = {}
    if '--carte' in sys.argv:
        for x in sys.argv[sys.argv.index('--carte') + 1].split(','): a, b = x.split('='); carte[int(a)] = float(b)
    FR, EN = sentences(f'{fr}/02-script/script.md'), sentences(f"{e['EP']}/02-script/script.md")
    spec = importlib.util.spec_from_file_location('plans', f'{fr}/04-decoupage/plans.py'); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
    mv = mover(FR, EN, carte)
    rows = [f" ({n!r}, {kind!r}, {mv(start)!r}, {desc!r}, [" + ', '.join(f'({mv(m)!r}, {dt!r}, {q!r})' for m, dt, q in evs) + ']),' for n, kind, start, desc, evs in P.PLANS]
    rel = os.path.relpath(f'{fr}/04-decoupage/plans.py', f"{e['EP']}/04-decoupage")
    os.makedirs(f"{e['EP']}/04-decoupage", exist_ok=True)
    open(f"{e['EP']}/04-decoupage/plans.py", 'w').write(f"# {e['CODE']} EN — written by outils/plans_en.py from {rel} (same shots and events ; markers moved to the EN sentences at the same relative place)."
        + (f" Carte FR=EN : {carte}." if carte else '') + f"\nQUEUE = {P.QUEUE!r}\nHOOK = {P.HOOK!r}\nPLANS = [\n" + '\n'.join(rows) + '\n]\n')
    print(e['CODE'], 'EN :', len(rows), 'plans')


if __name__ == '__main__':
    if '--test' in sys.argv:
        FR = ['Un deux trois quatre.', 'Cinq six.', 'Sept huit neuf dix.', 'Onze.']; EN = ['One two three four.', 'Five six seven eight nine ten.', 'Eleven.']
        f = mover(FR, EN, {2: 2.0, 3: 2.5, 4: 3.0})
        assert f((1, 2)) == (1, 2) and f((2, 0)) == (2, 0) and f((3, 0)) == (2, 3) and f((3, 'neuf')) == (2, 5) and f((4, 0)) == (3, 0), [f((3, 0)), f((3, 'neuf'))]
        print('plans_en.py : test OK'); raise SystemExit
    main()
