"""Étape 6, les vrais bruitages (skill real-sound) d'une longue ou d'un film : la liste des repères calculée sur le découpage, chaque son
pris dans la banque CC0 nan_serieux/sons/ (sons/LICENCES.md), posé à l'image près par le mix.py du skill. Écrit 06-son/cues.json,
06-son/sounddesign.json et 06-son/bruitages-reels.wav (sans master : outils/son.py les mixe avec la voix et la musique).
    python3 ~/MyStudio/outils/bruitages.py          (depuis le dossier de l'épisode)
Ce qui est propre au sujet vit dans l'épisode, 06-son/bruitages_sujet.py (gabarit : outils/gabarit_bruitages_sujet.py), exécuté ici avec
B(plan), F(plan), E(plan, k), c(), bed() sous la main :
  S = {nom: (fichier de la banque, début s, fin s, crête dB, eq)}     c(temps, nom, gain dB, pan)   un son sur un événement
  amb = bed(nom, fichier, début, fin, [plans], gain dB[, eq]) + …      une ambiance, seulement sur les plans où son lieu se voit
Un son s'arrête avec son plan (Kev, 2026-11-17) : un échantillon trop long pour son plan est coupé (fondu 0,15 s).
"""
import os, sys
if any(a in ('-h', '--help') for a in sys.argv[1:]): print(__doc__); sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import episode
_e = episode.trouve()
if _e['LSO'] == '1': sys.exit('ERREUR : les bruitages d\'un LSO se font avec son lso_son.py')
os.chdir(_e['EP']); CODE = _e['CODE']
if not os.path.exists('06-son/bruitages_sujet.py'): sys.exit('ERREUR : 06-son/bruitages_sujet.py absent (gabarit : outils/gabarit_bruitages_sujet.py)')
import json, os, subprocess
D = json.load(open('04-decoupage/decoupage.json'))
PL = {str(p['plan']): p for p in D['plans']}
E = lambda n, k: PL[n]['evenements'][k]['t']; B = lambda n: PL[n]['debut']; F = lambda n: PL[n]['fin']
BANK = os.path.abspath('../../../sons') + '/'
FPS = 24
S = {}
CUES = []   # (time, sample, gain dB, pan): every sound on the frame the picture computes (decoupage events)
def c(t, s, g=0, pan=0.): CUES.append((round(t, 3), s, g, pan))
def bed(name, f, a, b, shots, g, eq=None):
    return [dict(name=f'am.{name}.{n}', file=BANK + f, src_start=a, src_end=b, at=B(n), until=F(n), fade_in=.6, fade_out=.6, gain_db=g, width=.9, **({'eq': eq} if eq else {})) for n in shots]
amb = []
exec(compile(open('06-son/bruitages_sujet.py', encoding='utf-8').read(), '06-son/bruitages_sujet.py', 'exec'))   # S, the c() cues, the amb beds
# vent.mp3 whistles on a held note (Kev, 2026-11-13 on L004, again 2026-12-22 on L002): refused here, the lesson in LICENCES.md was not enough
if any('/vent.mp3' in '/' + f for f in [v[0] for v in S.values()] + [a['file'] for a in amb]): sys.exit("ERREUR : vent.mp3 siffle (note tenue vers 500-860 Hz) : prendre vent-neige.mp3")
# a sound stops with its shot (Kev, 2026-11-17): a cue whose sample would run past its shot gets a trimmed copy (fade 0.15 s)
SHOT_END = lambda t: next((p['fin'] for p in D['plans'] if p['debut'] - 1e-6 <= t < p['fin']), D['duree_finale'])
for i, (t, s0, g, p) in enumerate(CUES):
    f, a0, b0, pk, eq = S[s0]; room = SHOT_END(t) - t - .05
    if b0 - a0 > room:
        k = f'{s0}_cut{i}'; S[k] = (f, a0, a0 + max(.12, room), pk, eq); CUES[i] = (t, k, g, p)
json.dump({'fps': FPS, 'total': round(D['duree_finale'] * FPS), 'events': [{'f': t * FPS, 'kind': 'hit', 'id': f'fx:{s}:{i}', 'pan': p, 'weight': round(2 ** (g / 6), 3)} for i, (t, s, g, p) in enumerate(CUES)]},
          open('06-son/cues.json', 'w'), indent=0)
design = {'duration': D['duree_finale'], 'cues': '06-son/cues.json',
  'samples': {k: {'file': BANK + f, 'start': a, 'end': b, 'norm_peak_db': pk, 'eq': eq, 'fade_in': .005, 'fade_out': .15 if '_cut' in k else min(.3, (b - a) / 4)} for k, (f, a, b, pk, eq) in S.items()},
  'pools': {k: [k] for k in S},
  'rules': [{'name': f'r.{k}', 'match': {'id': f'^fx:{k}:'}, 'pool': k, 'mode': 'fixed', 'align': 'attack', 'pan': 'cue', 'weight_db': 6} for k in S],
  'ambience': amb, 'buses': {'sfx': {'gain_db': 0}, 'amb': {'gain_db': 0}}, 'master': {'lufs': -14, 'ceiling': .77, 'no_glue': True}}
json.dump(design, open('06-son/sounddesign.json', 'w'), indent=1, ensure_ascii=False)
PY = os.path.expanduser('~/earshot/.venv/bin/python'); SK = os.path.expanduser('~/.claude/skills/real-sound/scripts/')
W = os.environ.get('SON_TMP', f'/tmp/claude-1000/{CODE.lower()}-son')   # the skill's working files (cache, reports, trace): out of the agency folders
subprocess.run([PY, '-I', SK + 'mix.py', '--root', '.', '--design', '06-son/sounddesign.json', '--no-master', '--out', '06-son/bruitages-reels.wav', '--stems', W + '/stems',
                '--report', W + '/mix_report.json', '--trace', W + '/adds.json', '--cues-out', W + '/cues_sounded.json', '--cache', W + '/cache'], check=True)

