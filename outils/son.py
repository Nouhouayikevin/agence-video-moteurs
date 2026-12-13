"""Étape 6 d'une longue ou d'un film (FR ou EN) : la musique originale (vrais instruments de Lemo, CC0), les sons faits en code
(« tic » de la mise en lumière, tampons, compteurs), les vrais bruitages (06-son/bruitages-reels.wav, skill real-sound) et le mixage
sous la voix de montage. Écrit 06-son/musique.wav, bruitages.wav, <CODE>-mix.wav ; ensuite : bash outils/mux.sh.
    ~/lemo-opuscar/.venv/bin/python ~/MyStudio/outils/son.py          (depuis le dossier de l'épisode)
Ce qui est propre au sujet vit dans l'épisode, 06-son/son_sujet.py (gabarit : outils/gabarit_son_sujet.py), exécuté ici avec tout sous la main :
les motifs (listes (temps, demi-tons, durée)), la partition (band(), sting() aux cartes, drop() + tic() aux mises en lumière, wah(), fanfare()),
les sons faits en code (stamp, counter_ticks, room_tone, F, H) et TGT = {plan: niveau de la musique en dB} (défaut −29,5).
Repères : B(plan) début, F_(plan) fin, E(plan, k) k-ième événement de decoupage.json ; DUR ; cards = débuts des cartes de chapitre ; KEY se choisit dans son_sujet.py.
Mixage (RENDU.md §6) : musique ~11 dB sous la voix plan par plan, bruitages ≤ −27 dB par plan, plafond −6 dBFS avant le mux à −14 LUFS.
Refuse une voix de montage plus vieille que la voix ou le découpage (refaire outils/voix_montage.py d'abord).
"""
import os, sys
if any(a in ('-h', '--help') for a in sys.argv[1:]): print(__doc__); sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import episode
_e = episode.trouve()
if _e['LSO'] == '1': sys.exit('ERREUR : le son d\'un LSO se fait avec son lso_son.py')
os.chdir(_e['EP']); CODE = _e['CODE']
for _f in ('06-son/son_sujet.py', '06-son/bruitages-reels.wav'):
    if not os.path.exists(_f): sys.exit(f'ERREUR : {_f} absent (son_sujet.py : gabarit outils/gabarit_son_sujet.py ; bruitages-reels.wav : skill real-sound)')
import json, os, sys, numpy as np, soundfile as sf
from scipy.ndimage import uniform_filter1d
LEMO = os.path.expanduser('~/lemo-opuscar'); sys.path.insert(0, LEMO); sys.path.insert(0, LEMO + '/core/audio')
from core.audio import sampler as S
import sfx
from sfx import SR, add

S.seed(2026); RNG = np.random.default_rng(2026)
DEC = json.load(open('04-decoupage/decoupage.json'))
DUR = DEC['duree_finale']; N = int(round(DUR * SR))
PL = {str(p['plan']): p for p in DEC['plans']}
E = lambda n, k: PL[n]['evenements'][k]['t']
B = lambda n: PL[n]['debut']
F_ = lambda n: PL[n]['fin']
import os
for src in (f'03-voix/{CODE}-voix.wav', '04-decoupage/decoupage.json'):   # a stale montage voice put the old voice on the new cut (Kev, 2026-11-09): rebuild it first
    assert os.path.getmtime('04-decoupage/voix-montage.wav') >= os.path.getmtime(src), f'voix-montage.wav is older than {src}: run outils/voix_montage.py first'
voice, sr = sf.read('04-decoupage/voix-montage.wav'); assert sr == SR
voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]

mus = np.zeros((N, 2), np.float32); fx = np.zeros((N, 2), np.float32)
cx = np.zeros((N, 2), np.float32)   # the code-made sounds, on their own bus (review 2026-12-06: normalized with the beds they were crushed to −70 dB)
def note(t, inst, p, d, vel=.6, pan=0., g=1., buf=None, **kw):
    if 0 <= t < DUR: add(mus if buf is None else buf, S.note(inst, p, d, vel, **kw), t, g, pan)
def hit(t, inst, var=None, vel=.6, pan=0., g=1., buf=None, dur=None):
    if 0 <= t < DUR: add(mus if buf is None else buf, S.hit(inst, var, vel, dur), t, g, pan)

# ---------------- Harmony and motifs ----------------
CH = {'i': [0, 3, 7], 'I': [0, 4, 7], 'iv': [5, 8, 12], 'IV': [5, 9, 12], 'V': [7, 11, 14], 'VI': [8, 12, 15], 'VII': [10, 14, 17],
      'III': [3, 7, 10], 'vi': [9, 12, 16], 'ii': [2, 5, 9], 'bII': [1, 5, 8]}
# (beat, semitones above the key, length in beats) — the « Projet Pigeon » theme, D minor, 4 bars: i | V | iv | V
THEME = [(0, 0, .5), (.5, 3, .5), (1, 7, .5), (1.5, 5, .5), (2, 3, .75), (3, 2, .25), (3.5, 0, .5),
         (4, 7, .5), (4.5, 11, .5), (5, 14, .5), (5.5, 11, .5), (6, 7, 1), (7, -1, .75),
         (8, 5, .5), (8.5, 8, .5), (9, 12, .5), (9.5, 10, .5), (10, 8, .75), (11, 7, .25), (11.5, 5, .5),
         (12, 4, .5), (12.5, 2, .5), (13, 1, .5), (13.5, 2, .5), (14, 4, .5), (14.5, 1, .5), (15, -5, 1)]
TH_PROG = ['i', 'V', 'iv', 'V']
# Skinner's theme (major, bouncy): I | I | IV | V
SKIN = [(0, 0, .5), (.5, 4, .5), (1, 7, .5), (1.5, 9, .5), (2, 7, 1), (3, 4, .5), (3.5, 2, .5),
        (4, 0, .5), (4.5, 2, .5), (5, 4, .5), (5.5, 2, .5), (6, 0, 1.5),
        (8, 5, .5), (8.5, 9, .5), (9, 12, .5), (9.5, 9, .5), (10, 7, 1), (11, 4, .5), (11.5, 5, .5),
        (12, 7, .5), (12.5, 5, .5), (13, 4, .5), (13.5, 2, .5), (14, -1, 1.5)]
SK_PROG = ['I', 'I', 'IV', 'V']
# a slow, sad version for the attic and the end (minor, long notes)
LAMENT = [(0, 7, 2), (2, 5, 1), (3, 3, 1), (4, 2, 3), (7, -1, 1), (8, 0, 2), (10, 3, 1), (11, 2, 1), (12, 0, 4)]

def band(t0, t1, key=62, bpm=112, prog=TH_PROG, mel=THEME, mel_inst='bassoon', oct=0, style='pizz', lvl=1., mel_lvl=1., fade_in=0., fade_out=.6, swing=0.):
    """One cue: a groove in the given style from t0 to t1 (s), melody looped on the 4-bar grid."""
    beat = 60 / bpm; nb = int((t1 - t0) / beat)
    def amp(t): return lvl * min(1, (t - t0) / fade_in if fade_in else 1) * min(1, (t1 - t) / fade_out if fade_out else 1)
    for b in range(nb):
        t = t0 + b * beat; bar = b // 4; ch = CH[prog[bar % len(prog)]]; r = key - 12 + ch[0]; a = amp(t)
        if a <= 0: continue
        if style in ('pizz', 'march', 'jazz', 'mallet', 'chug'):
            if style == 'jazz':                                                       # walking jazz bass on every beat
                walk = [ch[0], ch[1], ch[2], ch[2] + 2][b % 4]; note(t, 'jazz_bass', key - 24 + walk, beat * .9, .65, -.1, .9 * a)
            elif style == 'march':
                if b % 2 == 0: note(t, 'tuba_stac', key - 24 + ch[0] + (7 if b % 4 == 2 else 0), beat * .5, .6, 0, .8 * a)
            elif b % 2 == 0: note(t, 'contrabass_pizz', key - 24 + ch[0] + (7 if b % 4 == 2 else 0), beat, .7, -.1, a)
        if style == 'pizz' and b % 2 == 1:                                            # off-beat pizzicato chords
            for k, iv in enumerate(ch): note(t + k * .012, 'violins_pizz', key + iv, beat * .5, .55, .25, .45 * a)
        if style == 'jazz':
            hit(t + beat / 2 + swing, 'snare2', 'taps', .35, .3, .25 * a)
            if b % 2 == 1: note(t, 'clarinet_stac', key + ch[1], beat * .4, .45, -.3, .35 * a)
        if style == 'march':
            hit(t, 'snare', 'on', .5 if b % 2 else .62, .15, .35 * a); hit(t + beat / 2, 'snare', 'on', .32, .15, .2 * a)
            if b % 2 == 1:
                for iv in ch: note(t, 'horn_stac', key + iv - 12, beat * .5, .5, .2, .3 * a)
        if style == 'mallet':                                                         # marimba ostinato in eighths
            for k in range(2): note(t + k * beat / 2, 'marimba', key + ch[(b * 2 + k) % 3] + (12 if (b * 2 + k) % 4 == 3 else 0), beat * .5, .5, .3, .5 * a)
        if style == 'chug':                                                           # train: spiccato cellos in eighths + brushes
            for k in range(2): note(t + k * beat / 2, 'cellos_spic', key - 12 + ch[0] + (7 if k else 0), beat * .5, .55 if k == 0 else .4, -.2, .7 * a)
            hit(t + beat / 2, 'snare2', 'taps', .3, .3, .2 * a)
        if style in ('pad', 'tension') and b % 4 == 0:                               # sustained strings, one chord per bar
            d = min(4 * beat, t1 - t) + .4
            for iv in ch: note(t, 'violas', key - 12 + iv + 12, d, .4, .2, .35 * a, attack=.5)
            note(t, 'cellos', key - 24 + ch[0], d, .45, -.2, .5 * a, attack=.5)
            if style == 'tension':
                note(t, 'violins_trem', key + 12 + ch[2], d, .35, .4, .25 * a, attack=.8)
                note(t, 'timpani', key - 24 + ch[0] + (12 if key - 24 + ch[0] < 41 else 0), 2, .45, 0, .45 * a)
    if mel:
        L = 16; reps = int(np.ceil(nb / L))
        for rep in range(reps):
            for bt, iv, ln in mel:
                t = t0 + (rep * L + bt) * beat
                if t >= t1 - .1: break
                a = amp(t) * mel_lvl
                if a > 0: note(t, mel_inst, key + 12 * oct + iv, ln * beat * .95, .6, -.25, .55 * a)

def sting(t, key=62):   # chapter card: timpani + harp rising + soft cymbal
    hit(t - .9, 'sus_cymbal', 'cresc', .45, 0, .35)
    note(t, 'timpani', key - 24 + 12 if key - 12 > 55 else key - 12, 2.5, .7, 0, .8)
    for k, iv in enumerate([0, 7, 12, 15, 19, 24]): note(t + k * .05, 'harp', key - 12 + iv, 2, .55, -.4 + k * .15, .5)
    note(t, 'horn', key - 12, 1.2, .5, .2, .45, attack=.05)

def wah(t, key=58, g=.6):   # sad trombone: « wah wah wah wahhh »
    for k, (st, d) in enumerate([(0, .35), (-1, .35), (-2, .35), (-3, 1.3)]):
        note(t + k * .38, 'trombone', key + st, d, .5, .1, g)

def fanfare(t, key=60, g=.5):   # little trumpet call
    for k, (iv, d) in enumerate([(0, .12), (4, .12), (7, .12), (12, .5)]): note(t + k * .13, 'trumpet_stac' if d < .3 else 'trumpet', key + iv, d, .65, .2, g)

def F(t, sig, g=1., pan=0., buf=None): add(cx if buf is None else buf, np.asarray(sig, np.float32), t, g, pan)
def H(t, inst, var=None, vel=.6, pan=0., g=1.): hit(t, inst, var, vel, pan, g, buf=cx)
def stamp(t): F(t, sfx.thump(1, 85), .5); H(t, 'woodblock', 'a', .5, 0, .35); F(t + .01, sfx.clack(.8), .25)
def tic(t):   # the channel's signature (S001, RENDU.md §6): crystal « tic » when the spotlight hits
    s = np.zeros(int(1.2 * SR)); tt = np.arange(len(s)) / SR
    for f, a in ((2637, 1), (5274, .5), (7902, .25)): s += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / .25)
    F(t, s, .22); F(t + .19, s, .07, .5); F(t + .31, s, .04, -.5)
def drop(t): note(t, 'timpani', 38, 3, .8, 0, .8); hit(t, 'bass_drum', None, .6, 0, .5)   # the bass that falls when the world goes dark (RENDU.md §3 bis)
def counter_ticks(t0, d, n=14, g=.9): [H(t0 + k * d / n, 'woodblock', 'a', .5, .2, g) for k in range(n)]   # a counter running: soft wood ticks
def room_tone(t0, t1, g=.03, lpf=500):   # quiet air under a room, so there is no dead silence
    d = t1 - t0; tt = sfx.t_(d); F(t0, sfx.lp(sfx.noise(d), lpf) * np.clip(tt / .5, 0, 1) * np.clip((d - tt) / .5, 0, 1), g, buf=fx)

cards = [p['debut'] for p in DEC['plans'] if p['plan'] == 'carte']   # chapter cards (start times)
exec(compile(open('06-son/son_sujet.py', encoding='utf-8').read(), '06-son/son_sujet.py', 'exec'))   # motifs, score, code-made sounds, TGT

# ---------------- The real foley (bruitages.py, skill real-sound), summed under the code sounds ----------------
real, sr = sf.read('06-son/bruitages-reels.wav'); assert sr == SR
real = np.pad(real, ((0, max(0, N - len(real))), (0, 0)))[:N]

# ---------------- Mix: music ducks under the voice (slow, so the 0,3 s breaths don't pump) ----------------
def rms(x): x = x[np.abs(x) > 1e-4]; return float(np.sqrt(np.mean(x ** 2))) if len(x) else 1.
vs = voice / rms(voice) * .1                                                                  # voice RMS ≈ −20 dBFS
venv = uniform_filter1d(np.abs(voice), int(.05 * SR))   # (the music also ducks under Musk: TGT['72'])
gate = uniform_filter1d((venv > .02 * np.abs(voice).max()).astype(float), int(.9 * SR))
duck = (1 - .6 * np.clip(gate * 1.6, 0, 1))[:, None]
mus *= .063 / rms(mus.mean(1)); fx = fx + real.astype(np.float32) * (.05 / rms(real.mean(1))) * 2.2; fx *= .05 / rms(fx.mean(1))
def leveled(buf, tgt_of, smooth=.4, up=True):   # each shot: music ≈ 11 dB under the voice; foley only ever turned down (RENDU.md §6: never above −27 dB per shot)
    g = np.ones(N)
    for p in DEC['plans']:
        a, b = int(p['debut'] * SR), int(p['fin'] * SR); tgt = tgt_of(str(p['plan']))
        if tgt is None: continue
        r = rms((buf[a:b] * (duck[a:b] if buf is mus else 1)).mean(1)); k = 10 ** (tgt / 20) / max(r, 1e-6)
        g[a:b] = np.clip(k, .2, 6 if up else 1)
    return buf * uniform_filter1d(g, int(smooth * SR))[:, None]
TGT = globals().get('TGT', {})   # per-shot music level (dB), from son_sujet.py; default -29.5 (measured: -31 left the music 14-15 dB under the voice)
mus = leveled(mus, lambda n: TGT.get(n, -29.5))
fx = leveled(fx, lambda n: -27, up=False)
if os.path.exists(f'06-son/{CODE}-reels-son.wav'):   # the real clips' own sound (outils/incruste.py --son), on the voice bus
    reel, sr2 = sf.read(f'06-son/{CODE}-reels-son.wav'); assert sr2 == SR; reel = np.pad(reel, ((0, max(0, N - len(reel))), (0, 0)))[:N]
else: reel = np.zeros((N, 2))
reel *= .1 / max(rms(reel.mean(1)), 1e-6)   # Musk's real voice at the narrator's level
cx *= .3 / max(float(np.abs(cx).max()), 1e-6)   # the loudest code sound (a stamp) at −10 dBFS; the chrono, counters, bulb, phone keep their ratios to it
end = np.clip((DUR - .5 - np.arange(N) / SR) / 5, 0, 1)[:, None]   # the end: 5 s fade of everything but the voice (it stops at 9:54), then 0,5 s of silence
mus *= end; fx *= end; cx *= end; reel *= end
mix = np.stack([vs, vs], 1) + reel + mus * duck + fx + cx
for c in range(2): mix[:, c] = sfx.limit(mix[:, c], .5)                                # −6 dBFS ceiling: leaves room for the +3 dB to −14 LUFS in mux.sh
sf.write('06-son/musique.wav', (mus * duck).astype(np.float32), SR)
sf.write('06-son/bruitages.wav', (fx + cx).astype(np.float32), SR)
sf.write(f'06-son/{CODE}-mix.wav', mix.astype(np.float32), SR)
print('mix', round(len(mix) / SR, 2), 's, peak', round(float(np.abs(mix).max()), 3))

