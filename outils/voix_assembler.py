"""Step 3 (common tool, every video: long, LSO, short; FR/EN) — assemble the sentence files (phrases/NNN.wav) into one voice: each sentence trimmed to its own sound, 20 ms fade in,
soft fade out (it fades, it doesn't stop dead), 0.3 s breath between sentences, Théo's sentences (03-voix/locuteurs.txt) brought to the narrator's level, a very light floor (−62 dB) so a pause is never dead silence.
A channel with [voix] in formats.toml: its own pauses, every group at the same level (raw voice, no radio effect to even it out).
Settings = the ones Kev validated on L004 (voix/VOIX.md). Run from the video's folder (episode or LSOn) with the Lemo venv:
    ~/lemo-opuscar/.venv/bin/python ~/MyStudio/outils/voix_assembler.py [first last] [out.wav]      (default: all → 03-voix/<CODE>-voix.wav)
Writes the start of each sentence in the assembled voice to <out>.json (used by the découpage).
"""
if __name__ == '__main__' and {'-h', '--help'} & set(__import__('sys').argv[1:]): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import glob, json, numpy as np, soundfile as sf
import os, sys; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import episode; E = episode.trouve(); os.chdir(E['EP'])   # common tool: the episode comes from the folder
SR = 48000
a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1, 999)
out = sys.argv[3] if len(sys.argv) > 3 else f"03-voix/{E['CODE']}-voix.wav"
files = [f for f in sorted(glob.glob('03-voix/phrases/[0-9][0-9][0-9].wav')) if a <= int(f[-7:-4]) <= b]
assert files, f"aucune phrase 03-voix/phrases/NNN.wav dans {E['EP']}"
R = json.load(open('03-voix/voix-reglage.json')) if os.path.exists('03-voix/voix-reglage.json') else None   # a channel with its own [voix] (voix_groupes.py)
theo = {l.split()[0] for l in open('03-voix/locuteurs.txt')} if os.path.exists('03-voix/locuteurs.txt') else set()   # série « Attends, quoi ? » : les phrases de Théo
rms = lambda x: np.sqrt(np.mean(x[np.abs(x) > np.abs(x).max() * .1] ** 2))   # level of the voiced part only
lv = {f: rms(sf.read(f)[0].reshape(-1)) for f in files} if theo or R else {}
ami = np.median([v for f, v in lv.items() if f[-7:-4] not in theo]) if theo or R else 0   # Théo's voice comes out ~5 dB louder: brought to the narrator's level
rng = np.random.default_rng(1); parts, starts, t = [], [], 0.
for i, f in enumerate(files):
    x, sr = sf.read(f); assert sr == SR, (f, sr)
    if x.ndim > 1: x = x.mean(1)
    loud = np.flatnonzero(np.abs(x) > np.abs(x).max() * 10 ** (-40 / 20))   # the sentence's own sound: louder than 40 dB under its peak
    x = x[max(0, loud[0] - int(.03 * SR)):loud[-1] + int(.12 * SR)]
    if R or f[-7:-4] in theo: x = x * (ami / lv[f])
    n_in, n_out = int(.02 * SR), int(.15 * SR)
    x[:n_in] *= np.linspace(0, 1, n_in); x[-n_out:] *= np.sin(np.linspace(np.pi / 2, 0, n_out))   # soft, rounded fade out
    starts.append(round(t, 3)); parts.append(x); t += len(x) / SR
    if i < len(files) - 1:
        p = .3 if not R else R['pause_paragraphe'] if int(files[i + 1][-7:-4]) in R['ouvre'] else R['pause']
        parts.append(np.zeros(int(p * SR))); t += p
v = np.concatenate(parts); v += rng.standard_normal(len(v)) * 10 ** (-62 / 20)   # light floor
sf.write(out, v.astype(np.float32), SR)
json.dump(dict(phrases=[int(f[-7:-4]) for f in files], debut=starts, duree=round(len(v) / SR, 3)), open(out[:-4] + '.json', 'w'), indent=0)
print(out, f'{len(v) / SR:.2f} s', len(files), 'phrases')
