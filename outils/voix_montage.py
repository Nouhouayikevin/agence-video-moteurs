# Étape 4 (outil commun, longue FR/EN) : la voix (déjà avec ses respirations) + les pauses de mise en scène du découpage → 04-decoupage/voix-montage.wav.
# Chaque pause tombe dans une respiration (avant une phrase) ; elle est remplie du même fond très léger que la voix (jamais un silence absolu).
# Lancer depuis le dossier de l'épisode, après caler.py :  ~/lemo-opuscar/.venv/bin/python ~/MyStudio/outils/voix_montage.py
import sys
if __name__ == '__main__' and {'-h', '--help'} & set(sys.argv[1:]): print(''.join(l[2:] for l in open(__file__) if l.startswith('# '))); raise SystemExit   # quick help: the header comments, nothing run
import json, numpy as np, soundfile as sf
import os, sys; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import episode; E = episode.trouve(); os.chdir(E['EP'])   # common tool: the episode comes from the folder
for f in ('04-decoupage/decoupage.json', f"03-voix/{E['CODE']}-voix.wav"): assert os.path.isfile(f), f'{f} absent (voix_assembler.py, puis caler.py, d\'abord)'
d = json.load(open('04-decoupage/decoupage.json')); v, sr = sf.read(f"03-voix/{E['CODE']}-voix.wav"); rng = np.random.default_rng(2)
parts, prev = [], 0
for p in sorted(d['pauses'], key=lambda p: p['a_voix']):
    i = int(p['a_voix'] * sr); parts += [v[prev:i], rng.standard_normal(int(p['duree'] * sr)) * 10 ** (-62 / 20)]; prev = i
parts += [v[prev:], rng.standard_normal(int(round(d['queue'] * sr))) * 10 ** (-62 / 20)]; out = np.concatenate(parts)   # + la fin sans voix (signature, écran de fin)
assert abs(len(out) / sr - d['duree_finale']) < .02, (len(out) / sr, d['duree_finale'])   # la voix fait exactement la durée du film
sf.write('04-decoupage/voix-montage.wav', out.astype(np.float32), sr); print(f'voix-montage.wav : {len(out) / sr:.2f} s')
