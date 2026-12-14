"""Étape 9 d'une longue ou d'un film : les extraits 9:16 (02-script/script.md §6). Écrit 05-rendu/film/ext.json, 09-export/E*-son.wav et
09-export/<CODE>-E*.srt ; ensuite : bash outils/extraits.sh (image en vrai vertical + son → <CODE>-E1.mp4 …).
    ~/lemo-opuscar/.venv/bin/python ~/MyStudio/outils/extraits.py          (depuis le dossier de l'épisode)
Chaque extrait = sa phrase d'accroche (voix x1…x6) sur une vraie scène 3D du film qui bouge, puis le passage de la longue coupé sur une vraie
phrase (cartes de chapitre retirées), fini net : pas de carte de fin, pas de « la suite sur la chaîne ». Son : le mix de la longue coupé aux
mêmes points, l'accroche sur une harpe douce. Durée dans l'intervalle de formats.toml ou refus.
Ce qui est propre au sujet vit dans l'épisode, 09-export/extraits_sujet.py (gabarit : outils/gabarit_extraits_sujet.py), exécuté ici avec
B(plan, dt), at(début de sous-titre), CUE, CARDS, idx sous la main :
  EX   = {'E1': (début s, fin s, 'x1'), …}          en temps du film
  HOOK = {'E1': dict(scenes=[[plan, temps, 0]], words=[[mot, temps, ligne], …]), …}   la scène qui bouge et la phrase choc mot par mot dès 1,2 s
  SCRIPT (facultatif) = {'x1': texte affiché, …}    sinon les lignes x1… de 02-script/voix-off.md
"""
import os, re, sys
if any(a in ('-h', '--help') for a in sys.argv[1:]): print(__doc__); sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import episode
_e = episode.trouve()
if _e['LSO'] == '1': sys.exit('ERREUR : lancer depuis le dossier de l\'épisode, pas d\'un LSO')
os.chdir(_e['EP']); CODE = _e['CODE']
if not os.path.exists('09-export/extraits_sujet.py'): sys.exit('ERREUR : 09-export/extraits_sujet.py absent (gabarit : outils/gabarit_extraits_sujet.py)')
import json, os, sys, numpy as np, soundfile as sf
LEMO = os.path.expanduser('~/lemo-opuscar'); sys.path.insert(0, LEMO); sys.path.insert(0, LEMO + '/core/audio')
from core.audio import sampler as S
from sfx import SR, add

D = json.load(open('04-decoupage/decoupage.json')); P = D['plans']
idx = {str(p['plan']): p for p in P if p['plan'] != 'carte'}
CARDS = [(p['debut'], p['fin']) for p in P if p['plan'] == 'carte']
C = json.load(open('05-rendu/film/subs.json'))['cues']
fin = lambda t: t + sum(p['duree'] for p in D['pauses'] if p['a_voix'] <= t + 1e-6)   # voice time → film time
CUE = [fin(c['t0']) for c in C]
def at(s):   # film time where the subtitle line starting with s begins (exactly one match)
    k = [i for i, c in enumerate(C) if c['text'].startswith(s)]; assert len(k) == 1, (s, k); return CUE[k[0]]
B = lambda n, dt=0: round(idx[n]['debut'] + dt, 2)
exec(compile(open('09-export/extraits_sujet.py', encoding='utf-8').read(), '09-export/extraits_sujet.py', 'exec'))   # EX, HOOK (+ SCRIPT)
for _k in ('EX', 'HOOK'): assert _k in globals(), f'09-export/extraits_sujet.py : {_k} manquant'
assert set(EX) == set(HOOK), f'EX et HOOK : mêmes extraits attendus ({sorted(EX)} / {sorted(HOOK)})'
mix, sr = sf.read(f'06-son/{CODE}-mix.wav'); assert sr == SR
def fade(x, a=.04, b=.04):
    x = x.copy(); na, nb = int(a * SR), int(b * SR); x[:na] *= np.linspace(0, 1, na)[:, None]; x[-nb:] *= np.linspace(1, 0, nb)[:, None]; return x
def harp(d, root=65):   # soft harp bed under a hook
    buf = np.zeros((int(d * SR), 2), np.float32)
    for k in range(int(d / .42)): add(buf, S.note('harp', root + [0, 7, 12, 15, 12, 7][k % 6], 1.2, .45), k * .42, .3, -.2 + .1 * (k % 4))
    return fade(buf, .05, .15)   # .15, not .6: a .6 s fade left a dead half-second before the passage (Earshot, 2026-12-07)
def cut(a, b):   # [a, b) minus the chapter cards (they sit in voice pauses)
    segs = [[a, b]]
    for c0, c1 in CARDS:
        segs = [s for x, y in segs for s in ([[x, y]] if c1 <= x or c0 >= y else [[x, c0], [c1, y]]) if s[1] - s[0] > .05]
    return segs
out = {}
for name, (a, b, hv) in EX.items():
    segs = cut(a, b)
    hook, _ = sf.read(f'03-voix/phrases/{hv}.wav'); ht = open(f'03-voix/phrases/{hv}.txt').read().strip()
    vs = lambda v: np.stack([v, v], 1) / (np.sqrt(np.mean(v[np.abs(v) > 1e-4] ** 2)) + 1e-9) * .05   # same voice level as the mix (-6 dB ceiling in son.py)
    hd = len(hook) / SR + .7
    parts = [harp(hd) * .5]; parts[0][int(.25 * SR):int(.25 * SR) + len(hook)] += vs(hook)
    lead = int(.6 * SR); s0 = int(segs[0][0] * SR); parts[0][-lead:] += mix[s0 - lead:s0] * np.linspace(0, 1, lead)[:, None] ** 2   # the film's music leads in under the harp's tail: no dead half-second at ~5 s (Earshot: −44 to −55 LUFS gaps, 2026-12-07)
    for s0, s1 in segs: parts.append(fade(mix[int(s0 * SR):int(s1 * SR)]))
    parts[-1] = fade(parts[-1], .04, .35)   # clean end on the last sentence
    snd = np.concatenate(parts).astype(np.float32); sf.write(f'09-export/{name}-son.wav', snd, SR)
    dur = len(snd) / SR
    import duree; lo, hi = duree.intervalle('extrait'); assert lo <= dur <= hi, f'{name} : {dur:.1f} s hors de {lo}-{hi} s (formats.toml)'
    out[name] = dict(dur=round(dur, 3), hook=dict(d=round(hd, 3), text=ht, **HOOK[name]), end=dict(d=0, text=''), segs=[[round(x, 3), round(y, 3)] for x, y in segs])
    print(name, f'{int(dur // 60)}:{dur % 60:04.1f}', len(segs), 'morceaux', [f'{x:.2f}–{y:.2f}' for x, y in segs])
json.dump(out, open('05-rendu/film/ext.json', 'w'), ensure_ascii=False, indent=1)

# .srt of each extract (the long film's cues cut at the same points, plus the hook line, written as spoken in the script)
cues = [(CUE[i] - .05, CUE[i + 1] - .05 if i + 1 < len(C) else 1e9, c['text']) for i, c in enumerate(C)]
ts = lambda s: '%02d:%02d:%02d,%03d' % (s // 3600, s % 3600 // 60, s % 60, round(s % 1 * 1000) % 1000)
if 'SCRIPT' not in globals():   # the hook lines as displayed (digits): the x1…x6 lines of 02-script/voix-off.md
    _v = open('02-script/voix-off.md', encoding='utf-8').read(); SCRIPT = dict(re.findall(r'^(x\d) ?: (.+)$', _v, re.M))
for name, x in out.items():
    x['hook']['text'] = SCRIPT[EX[name][2]]   # digits on screen, not the spelled-out numbers sent to the voice
    rows = [(.25, x['hook']['d'] - .1, x['hook']['text'])]; off = x['hook']['d']
    for a, b in x['segs']:
        rows += [(max(t0, a) - a + off, min(t1, b) - a + off, s) for t0, t1, s in cues if min(t1, b) - max(t0, a) > .3]; off += b - a   # a line that only grazes the cut belongs to the other side
    open(f'09-export/{CODE}-{name}.srt', 'w').write('\n'.join(f'{i + 1}\n{ts(a)} --> {ts(b)}\n{s}\n' for i, (a, b, s) in enumerate(rows)))
json.dump(out, open('05-rendu/film/ext.json', 'w'), ensure_ascii=False, indent=1)

