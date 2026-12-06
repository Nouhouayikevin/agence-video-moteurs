#!/usr/bin/env python3
"""incruste.py : pose les vrais extraits (vidéos, images) SOUS le film rendu, par écran vert (MEMOIRE règles 41-42, RENDU.md §2 bis).

usage : python3 outils/incruste.py <film-muet.mp4> <reels.json> <sortie.mp4> [--son <reels-son.wav>] [--medias <dossier>]
        (sur la machine Google : l'encodage d'un film entier est un calcul lourd)

Le film peint en vert pur (#00FF00) la zone où va le vrai (plein écran, ou un cadre dessiné en pixel autour) ; nos sous-titres,
mots-clés et cadres restent par-dessus. reels.json (écrit par le découpage) :
  {"medias": "~/agence-medias/nan_serieux/F002-gta6", "w": 1920, "h": 1080,
   "couches": [{"src": "speed-fin.mp4", "t": 12.4, "in": 81.2, "d": 3.5, "rect": [0, 0, 1920, 1080],
                "crop": [x, y, w, h] (facultatif, dans la source), "vol": 1.0 (son de l'extrait, 0 = muet), "fade": 0.08}]}
  t = début dans le film ; in = début dans la source ; d = durée ; rect = où, dans l'image du film. Une image (jpg/png) tient d secondes.
Sortie : la vidéo incrustée (H.264, même cadence, sans son) et, avec --son, un .wav 48 kHz de la durée du film avec le son des extraits
(chacun à son volume, fondu court), que le mixage pose à côté de la voix.
"""
import json, os, subprocess, sys

def dur(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).strip())

MAXL = int(os.environ.get('MAXL', 20))   # layers per ffmpeg pass at most (~2 GB of RAM)
CHUNK = float(os.environ.get('CHUNK', 60))   # seconds of film per ffmpeg pass (2026-12-06: one pass with 247 inputs took 10.8 GB of RAM + 15 GB of swap and froze the PC)

def layers_in(L, a, b):
    """the layers that overlap [a, b), cut to it, with t relative to a"""
    out = []
    for c in L:
        t0, t1 = c['t'], c['t'] + c['d']
        if t1 <= a or t0 >= b: continue
        s, e = max(t0, a), min(t1, b); c2 = dict(c, t=s - a, d=e - s)
        c2['in'] = c.get('in', 0) + (s - t0); out.append(c2)
    return out

def main(a):
    if not a or a[0] in ('-h', '--help') or len(a) < 3: print(__doc__); return 0
    film, spec, out = a[0], json.load(open(a[1], encoding='utf-8')), a[2]
    son = a[a.index('--son') + 1] if '--son' in a else None
    med = os.path.expanduser(a[a.index('--medias') + 1] if '--medias' in a else spec['medias'])
    W, H, L, D = spec.get('w', 1920), spec.get('h', 1080), spec['couches'], dur(film)
    for c in L:
        assert os.path.exists(os.path.join(med, c['src'])), 'média absent : ' + c['src'] + ' (python3 outils/medias.py <épisode>)'
    tmp = out + '.morceaux'; os.makedirs(tmp, exist_ok=True); parts = []
    cuts, a0 = [], 0.
    while a0 < D - 1e-6:   # windows of CHUNK s at most, halved until they hold MAXL layers or fewer (a dense minute had 105 → 9.9 GB)
        b0 = min(D, a0 + CHUNK)
        while len(layers_in(L, a0, b0)) > MAXL and b0 - a0 > 2: b0 = a0 + round((b0 - a0) / 2 * 24) / 24
        cuts.append((a0, b0)); a0 = b0
    n = len(cuts)
    for k, (a0, b0) in enumerate(cuts):
        part = os.path.join(tmp, f'{k:03d}.mp4'); parts.append(part)
        LL = layers_in(L, a0, b0); d = b0 - a0
        inp = ['-ss', f'{a0:.3f}', '-t', f'{d:.3f}', '-i', film]; fl = [f'color=c=black:s={W}x{H}:d={d:.3f}:r=24[b0]']
        for i, c in enumerate(LL, 1):
            src = os.path.join(med, c['src']); img = src.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
            inp += (['-loop', '1', '-t', f"{c['d']:.3f}"] if img else ['-ss', f"{c['in']:.3f}", '-t', f"{c['d']:.3f}"]) + ['-i', src]
            x, y, w, h = c['rect']; cr = f"crop={c['crop'][2]}:{c['crop'][3]}:{c['crop'][0]}:{c['crop'][1]}," if c.get('crop') else ''
            fl.append(f"[{i}:v]{cr}scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=24,setpts=PTS-STARTPTS+{c['t']:.3f}/TB[v{i}]")
            fl.append(f"[b{i-1}][v{i}]overlay={x}:{y}:eof_action=pass:enable='between(t,{c['t']:.3f},{c['t'] + c['d']:.3f})'[b{i}]")
        fl.append(f"[0:v]setpts=PTS-STARTPTS,chromakey=0x00ff00:0.18:0.04[k];[b{len(LL)}][k]overlay=0:0:shortest=1[v]")
        r = subprocess.call(['ffmpeg', '-nostdin', '-y', '-v', 'error'] + inp + ['-filter_complex', ';'.join(fl), '-map', '[v]', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-an', part])
        if r: print('ERREUR morceau', k); return r
        print(f'morceau {k + 1}/{n} ({len(LL)} extraits)', flush=True)
    with open(os.path.join(tmp, 'liste.txt'), 'w') as f: f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    r = subprocess.call(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'liste.txt'), '-c', 'copy', out])
    if r: return r
    aud = [c for c in L if son and c.get('vol', 0) > 0 and not c['src'].lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
    if son and aud:   # the extracts' own sound: only the clips that have one, a light pass
        inp, fl = [], []
        for i, c in enumerate(aud):
            inp += ['-ss', f"{c.get('in', 0):.3f}", '-t', f"{c['d']:.3f}", '-i', os.path.join(med, c['src'])]; fd = c.get('fade', .08); ms = int(c['t'] * 1000)
            fl.append(f"[{i}:a]aresample=48000,volume={c['vol']},afade=t=in:d={fd},afade=t=out:st={max(0, c['d'] - fd):.3f}:d={fd},adelay={ms}|{ms}[a{i}]")
        fl.append(f"{''.join(f'[a{i}]' for i in range(len(aud)))}amix=inputs={len(aud)}:normalize=0,apad=whole_dur={D:.3f}[a]")
        r = subprocess.call(['ffmpeg', '-nostdin', '-y', '-v', 'error'] + inp + ['-filter_complex', ';'.join(fl), '-map', '[a]', '-ar', '48000', '-ac', '2', son])
        if r: return r
    import shutil; shutil.rmtree(tmp)
    d2 = dur(out); assert abs(d2 - D) < .1, f'durée {d2:.2f} ≠ film {D:.2f}'
    print('incrusté :', out, f'({len(L)} extraits, {n} morceaux, {d2:.1f} s)', ('+ son : ' + son) if son and aud else '')
    return 0

if __name__ == '__main__':
    assert layers_in([{'t': 50, 'd': 20, 'in': 5}], 60, 120) == [{'t': 0, 'd': 10, 'in': 15}]   # self-check: a layer cut at a chunk start keeps its source position
    sys.exit(main(sys.argv[1:]))
