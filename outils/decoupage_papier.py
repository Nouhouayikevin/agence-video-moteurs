"""Histoire en papier (une page three.js qui cale ses plans sur les mots) : écrit ce que le contrôle final attend, d'après le film lui-même.
    ~/lemo-opuscar/.venv/bin/python outils/decoupage_papier.py      (depuis l'épisode, après calage.py et main.js ; à refaire si l'un des deux change)
→ 04-decoupage/decoupage.json (plans, durée finale) et 04-decoupage/voix-montage.wav (la voix à son instant dans la vidéo)."""
import json, os, re, sys, unicodedata
import numpy as np, soundfile as sf
if {'-h', '--help'} & set(sys.argv[1:]): print(__doc__); sys.exit(0)
CODE = os.path.basename(os.getcwd()).split('-')[0]
norm = lambda s: re.sub(r'[^a-z0-9]', '', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn'))
d = json.load(open('05-rendu/film/cues.json')); AVANT = d.get('avant', d['mots'][0][0]); S, deb = '', {}
for t, w in d['mots']: deb[len(S)] = t; S += norm(w)
debuts, textes, p = [], [], 0
for _, bout in re.findall(r"^plan\((['\"])(.+?)\1, '", open('05-rendu/film/main.js').read(), re.M):
    i = S.find(norm(bout), p)
    while i >= 0 and i not in deb: i = S.find(norm(bout), i + 1)
    assert i >= 0, f'introuvable dans la voix : {bout}'
    p = i; debuts.append(round(deb[i] - .08, 3)); textes.append(bout)
debuts[0] = 0.0; fins = debuts[1:] + [d['duree']]
assert all(b > a for a, b in zip(debuts, fins)), 'plans dans le désordre'
v, sr = sf.read(f'03-voix/{CODE}-voix.wav'); v = v.mean(1) if v.ndim > 1 else v
m = np.zeros(round(d['duree'] * sr)); a = round(AVANT * sr); m[a:a + len(v)] = v[:len(m) - a]
sf.write('04-decoupage/voix-montage.wav', m, sr)
json.dump(dict(langue='fr', voix=f'03-voix/{CODE}-voix.wav', format='16:9', duree_voix=round(len(v) / sr, 3), queue=round(d['duree'] - AVANT - len(v) / sr, 3),
               pauses=[dict(a_voix=0, duree=AVANT)], duree_finale=d['duree'],
               plans=[dict(plan=n + 1, style='T', debut=a, fin=b, duree=round(b - a, 3), quoi=q, flou='', evenements=[]) for n, (a, b, q) in enumerate(zip(debuts, fins, textes))]),
          open('04-decoupage/decoupage.json', 'w'), ensure_ascii=False, indent=1)
print(f'{len(debuts)} plans, {d["duree"]} s')
