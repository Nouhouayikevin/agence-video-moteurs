"""Step 4 (common tool) for the LSO of an episode (shorts made from the long film's engine): puts the shots of LSOn/04-decoupage/plans.py on the voice.
Usage, from the LSO folder:  python3 ~/MyStudio/outils/lso_decoupage.py      (called by outils/build_lso.sh)
Reads   LSOn/02-script/script.md (« ## Texte », the same sentence split as outils/phrases_court.py) and LSOn/03-voix/LSOn-voix.json (sentence starts).
Writes  LSOn/04-decoupage/decoupage.json + decoupage.md (the table), LSOn/05-rendu/film/subs.json (subtitles: script words, digits as written).
A marker is (sentence, word): word 0 = sentence start, an int = the k-th word, a text = the first word that contains it (accents/case ignored);
its time is estimated inside the sentence by its share of letters (no whisper words for the shorts). A text not found stops the script.
"""
if __name__ == '__main__' and {'-h', '--help'} & set(__import__('sys').argv[1:]): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import json, re, sys, unicodedata, importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import episode
_e = episode.trouve(); assert _e['LSO'] == '1', f"{_e['EP']} n'est pas un LSO"
L = _e['CODE']; E = _e['EP']
src = open(f'{E}/02-script/script.md', encoding='utf-8').read()
body = src.split(next(k for k in ('## Le texte', '## The text', '## Text') if k in src))[1].split('\n## ')[0]   # FR and EN scripts
SENT = []
for line in body.splitlines()[1:]:
    line = line.strip()
    if line and not line.startswith(('#', '(')): SENT += [x for x in re.split(r'(?<=[.?!…»"])\s+(?=[A-ZÀÂÉÈÊÎÔÙÅ0-9«"])', line) if x]
V = json.load(open(f'{E}/03-voix/{L}-voix.json')); assert len(V['phrases']) == len(SENT), (len(V['phrases']), len(SENT))
ST = V['debut'] + [V['duree']]
END = [ST[i + 1] - (.3 if i + 1 < len(SENT) else 0) for i in range(len(SENT))]   # assembler.py leaves a 0.3 s breath between sentences
norm = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
def at(p, k=0):   # time of marker (sentence p, 1-based; word k)
    s, w = SENT[p - 1], SENT[p - 1].split()
    if k == 0: return ST[p - 1]
    if isinstance(k, str): i = next((i for i, x in enumerate(w) if norm(k) in norm(x)), None); assert i is not None, f'{L}: « {k} » absent de la phrase {p} : {s}'
    else: i = min(k, len(w) - 1)
    share = len(norm(''.join(w[:i]))) / max(1, len(norm(s)))
    return round(ST[p - 1] + share * (END[p - 1] - ST[p - 1]), 2)
spec = importlib.util.spec_from_file_location('plans', f'{E}/04-decoupage/plans.py'); P = importlib.util.module_from_spec(spec); P.at = at; spec.loader.exec_module(P)
QUEUE = P.QUEUE   # calm seconds after the last sentence (signature)
DUR = round(V['duree'] + QUEUE, 2)
plans = []
for i, (n, kind, start, desc, evs) in enumerate(P.PLANS):
    plans.append(dict(plan=n, type=kind, debut=round(at(*start) if i else 0, 2), description=desc, evenements=[dict(t=round(at(*m) + dt, 2), quoi=q) for m, dt, q in evs]))
for a, b in zip(plans, plans[1:] + [None]): a['fin'] = b['debut'] if b else DUR
for p in plans:
    assert all(p['debut'] - .01 <= e['t'] < p['fin'] for e in p['evenements']), (p['plan'], [e['t'] for e in p['evenements']], p['debut'], p['fin'])
    assert p['fin'] - p['debut'] <= 13.5, f"plan {p['plan']} trop long ({p['fin'] - p['debut']:.1f} s)"
D = dict(langue=_e['LANGUE'], voix=f'03-voix/{L}-voix.wav', format='9:16', duree_voix=V['duree'], queue=QUEUE, pauses=[], duree_finale=DUR, plans=plans)
os.makedirs(f'{E}/04-decoupage', exist_ok=True); json.dump(D, open(f'{E}/04-decoupage/decoupage.json', 'w'), ensure_ascii=False, indent=1)
# subtitles: one cue per sentence; a long sentence is cut at its middle comma / colon / « … », time shared by letters
cues = []
for i, s in enumerate(SENT):
    parts = [s]
    if len(s) > 58:
        cuts = [m.end() for m in re.finditer(r'(…|:|,)\s', s)]
        if cuts: c = min(cuts, key=lambda c: abs(c - len(s) / 2)); parts = [s[:c].strip(), s[c:].strip()]
    t, n = ST[i], len(norm(s))
    for x in parts: cues.append(dict(t0=round(t, 3), text=x)); t += len(norm(x)) / max(1, n) * (END[i] - ST[i])
os.makedirs(f'{E}/05-rendu/film', exist_ok=True); json.dump(dict(cues=cues), open(f'{E}/05-rendu/film/subs.json', 'w'), ensure_ascii=False, indent=1)
# the table for decoupage.md
hd = sum(p['fin'] - p['debut'] for p in plans if p['type'] == 'H') / DUR
rows = [f"| {p['plan']} | {p['type']} | {p['debut']:.1f}–{p['fin']:.1f} | {p['fin'] - p['debut']:.1f} | {p['description']} | " + ' · '.join(f"{e['t']:.1f} {e['quoi']}" for e in p['evenements']) + ' |' for p in plans]
open(f'{E}/04-decoupage/decoupage.md', 'w').write(f"""# {L} — Découpage (étape 4, pilote automatique, calé sur la voix)

> Fait par `outils/lso_decoupage.py` (depuis {L}) depuis `plans.py` (repères phrase/mot, temps estimés dans la phrase à la part de lettres). Source de vérité : `decoupage.json`.
> 9:16 natif, {len(plans)} plans, {DUR:.1f} s ({int(DUR // 60)}:{DUR % 60:04.1f}) dont {QUEUE} s calmes après la dernière phrase · HD-2D {hd:.0%}. H = HD-2D (maquette voxel).
> Les 3 premières secondes (script) : {P.HOOK}

| Plan | Type | Temps | Durée | Ce qu'on voit | Événements |
|---|---|---|---|---|---|
""" + '\n'.join(rows) + '\n')
print(L, f'{DUR:.1f} s', len(plans), 'plans', len(cues), 'sous-titres')
