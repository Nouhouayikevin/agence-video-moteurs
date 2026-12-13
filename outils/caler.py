"""Étape 4 d'une longue ou d'un film (FR ou EN) : cale les plans du script sur la voix, phrase par phrase. Sorties : 04-decoupage/decoupage.json
et, à l'écran, la table pour decoupage.md.
    ~/lemo-opuscar/.venv/bin/python ~/MyStudio/outils/caler.py > 04-decoupage/caler-sortie.txt     (depuis le dossier de l'épisode)
Lit 03-voix/<CODE>-voix.json (+ .wav) et 03-voix/mots.json. Ce qui est propre au sujet vit dans l'épisode, 04-decoupage/plans_sujet.py
(gabarit : outils/gabarit_plans_sujet.py), exécuté ici avec at, word, quiet, card, NUM sous la main :
  PAUSES = [(repère, durée s, raison, ouvre)]   ouvre = '' (prolonge le plan d'avant) | 'ouvre' | 'carte' (carte de chapitre) | 'reel' (vrai extrait avec son son)
  REEL = {repère: (n° de plan, style, ce qu'on voit)}   les vrais extraits joués dans une pause 'reel'
  SIGNATURE, CALME = 4.0, 10.0                  fin maison puis écran de fin YouTube sans texte (PRODUCTION « La fin d'une vidéo »)
  P = [(n°, style H|P|V, repère de début, ce qu'on voit, flou, [(repère, événement)])]
  repère = n° de phrase (03-voix/phrases/NNN.txt) ou (phrase, 'mot') ; 'mot#2' = 2e fois ; NUM.update(...) pour les nombres que whisper écrit en chiffres.
Une coupe en début de phrase tombe dans la respiration (début − 0,12 s) ; une pause au milieu d'une phrase tombe dans le vrai silence le plus
proche du mot, jamais dans un mot (RENDU.md §7). Refuse : un mot introuvable, aucun silence près d'une coupe, un plan de durée nulle, un événement hors de son plan.
"""
import os, sys
if any(a in ('-h', '--help') for a in sys.argv[1:]): print(__doc__); sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import episode
_e = episode.trouve()
if _e['LSO'] == '1': sys.exit('ERREUR : un LSO se découpe avec outils/lso_decoupage.py')
os.chdir(_e['EP']); CODE, LANGUE = _e['CODE'], _e['LANGUE']
if not os.path.exists('04-decoupage/plans_sujet.py'): sys.exit('ERREUR : 04-decoupage/plans_sujet.py absent (gabarit : outils/gabarit_plans_sujet.py)')
import json, re, unicodedata, numpy as np, soundfile as sf

def norm(w):
    w = unicodedata.normalize('NFD', w.lower()); return re.sub(r'[^a-z0-9]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))
V = json.load(open(f'03-voix/{CODE}-voix.json')); PH, FIN = V['debut'], V['duree']
TOK = [(s['offsets']['from'] / 1000, norm(s['text'])) for s in json.load(open('03-voix/mots.json'))['transcription'] if norm(s['text'])]
_v, _sr = sf.read(f'03-voix/{CODE}-voix.wav')

NUM = dict(un='1', deux='2', trois='3', quatre='4', cinq='5', six='6', neuf='9', onze='11', seize='16', trente='30', cent='100')
def word(p, m):   # time of word m in sentence p (whisper runs a little early: the picture changes just before the word, which helps reading)
    m, k = (m.split('#') + ['1'])[:2]; k = int(k); a = PH[p - 1] - .4; b = PH[p] if p < len(PH) else FIN
    c = norm(m); n = NUM.get(c)
    ok = lambda w: w.startswith(c) or (len(c) > 3 and c in w) or (len(w) > 4 and w in c) or (n is not None and w.startswith(n))
    hits = [t for t, w in TOK if a <= t < b and ok(w)]
    assert len(hits) >= k, f'mot « {m} » introuvable dans la phrase {p}'
    return max(hits[k - 1], PH[p - 1])
def quiet(t, a=-.6, b=.25):   # the quietest 20 ms of the real voice around t (the comma's silence is often just before the word)
    i0, w = max(0, int((t + a) * _sr)), int(.02 * _sr); e = [np.sqrt(np.mean(_v[i0 + k:i0 + k + w] ** 2)) for k in range(0, int((b - a) * _sr) - w, w // 2)]
    assert min(e) < 10 ** (-45 / 20), f'aucun vrai silence près de {t:.2f} s'   # never cut inside a word
    return (i0 + int(np.argmin(e)) * w // 2 + w // 2) / _sr
def at(r):   # voice time of a marker (phrase, mot|None)
    p, m = r if isinstance(r, tuple) else (r, None)
    return (0. if p == 1 else PH[p - 1] - .12) if m is None else word(p, m)


card = lambda titre: round(len(titre) / 15 + 1.5, 1)   # titre ÷ 15 + 1,5 s (PRODUCTION étape 4)
exec(compile(open('04-decoupage/plans_sujet.py', encoding='utf-8').read(), '04-decoupage/plans_sujet.py', 'exec'))
for _k in ('PAUSES', 'REEL', 'SIGNATURE', 'CALME', 'P'): assert _k in globals(), f'04-decoupage/plans_sujet.py : {_k} manquant'

CUT = {}
for r, d, *_ in PAUSES:
    t = at(r); CUT[r] = t if not isinstance(r, tuple) else quiet(t)
def final(t):   # voice time → film time (after the pauses)
    return t + sum(d for r, d, *_ in PAUSES if CUT[r] <= t + 1e-6)
OUVRE = {}   # pauses that open the next shot (its start moves back by their length)
for r, d, why, o in PAUSES:
    if o: OUVRE.setdefault(r, []).append((d, why, o))
def start(r):
    t = CUT.get(r, at(r)); return final(t) - sum(d for d, *_ in OUVRE.get(r, []))

shots = []
for k, (n, st, r, quoi, flou, ev) in enumerate(P):
    a = start(r); b = start(P[k + 1][2]) if k + 1 < len(P) else final(FIN) + .5
    for d, why, o in OUVRE.get(r, []):
        if o == 'carte':   # the chapter card sits in the pause, the shot starts after it
            shots.append(dict(plan='carte', style='P', debut=round(a, 2), fin=round(a + d, 2), duree=d, quoi=why[8:-2], flou='', evenements=[])); a += d
        elif o == 'reel':   # the real clip with its own sound plays in the pause
            rn, rs, rq = REEL[r]; shots.append(dict(plan=rn, style=rs, debut=round(a, 2), fin=round(a + d, 2), duree=d, quoi=rq, flou='', evenements=[])); a += d
        elif o == 'ouvre': pass
    shots.append(dict(plan=n, style=st, debut=round(a, 2), fin=round(b, 2), duree=round(b - a, 2), quoi=quoi, flou=flou,
                      evenements=[dict(t=round(max(final(at(e)), a), 2), quoi=q) for e, q in ev]))
end = shots[-1]['fin']
shots += [dict(plan=111, style='P', debut=round(end, 2), fin=round(end + SIGNATURE, 2), duree=SIGNATURE, quoi="Signature « NAN, SÉRIEUX ?! » (« ?! » magenta) sur le tableau du garage", flou='', evenements=[dict(t=round(end + .3, 2), quoi="« tic » signature")]),
          dict(plan=112, style='H', debut=round(end + SIGNATURE, 2), fin=round(end + SIGNATURE + CALME, 2), duree=CALME, quoi="Écran de fin YouTube : la rue de Belville la nuit, la porte du garage fermée, la lumière de l'ampoule dessous, aucun texte", flou='', evenements=[])]
assert all(s['duree'] > 0 for s in shots), [s['plan'] for s in shots if s['duree'] <= 0]
for s in shots: assert all(s['debut'] - 1e-6 <= e['t'] <= s['fin'] + 1e-6 for e in s['evenements']), (s['plan'], s['debut'], s['fin'], [e['t'] for e in s['evenements']])
TOT = shots[-1]['fin']; assert abs(end - .5 - final(FIN)) < .01
json.dump(dict(langue=LANGUE, voix=f'03-voix/{CODE}-voix.wav', format='16:9', duree_voix=FIN, queue=round(TOT - final(FIN), 2),
               pauses=[dict(repere=list(r) if isinstance(r, tuple) else r, a_voix=round(CUT[r], 3), duree=d, raison=w, ouvre=o) for r, d, w, o in PAUSES],
               duree_finale=round(TOT, 2), plans=shots), open('04-decoupage/decoupage.json', 'w'), ensure_ascii=False, indent=1)

dur = lambda st: sum(s['duree'] for s in shots if s['style'] == st)
print(f"voix {FIN:.1f} s + pauses {sum(d for _, d, *_ in PAUSES):.1f} s + fin {TOT - final(FIN):.1f} s = {TOT:.1f} s ({int(TOT // 60)}:{TOT % 60:04.1f}) ; avant l'écran de fin {TOT - CALME:.1f} s ({int((TOT - CALME) // 60)}:{(TOT - CALME) % 60:04.1f})")
print(f"HD-2D {100 * dur('H') / TOT:.0f} % · pixel {100 * dur('P') / TOT:.0f} % · vrai plein écran {100 * dur('V') / TOT:.0f} % · {len(shots)} plans")
gaps = []
for s in shots:
    ts = sorted({s['debut']} | {e['t'] for e in s['evenements']} | {s['fin']}); gaps += [(round(b - a, 1), str(s['plan'])) for a, b in zip(ts, ts[1:])]
print('plus longs moments sans événement :', sorted(gaps, reverse=True)[:15])
for s in shots:
    ev = " · ".join(f"{e['t']:.1f} {e['quoi']}" for e in s['evenements'])
    print(f"| {s['plan']} | {s['style']} | {s['debut']:.1f}–{s['fin']:.1f} | {s['duree']:.1f} | {s['quoi']} | {ev} |")

