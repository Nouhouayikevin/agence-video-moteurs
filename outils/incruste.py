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
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import encodeur   # NVENC when the machine has it

_DIMS = {}
def dims(src):   # width, height of a media file (cached)
    if src not in _DIMS:
        o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.split(',')
        _DIMS[src] = (int(o[0]), int(o[1]))
    return _DIMS[src]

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
        LL = layers_in(L, a0, b0); d = b0 - a0; NF = round(b0 * 24) - round(a0 * 24)   # frames of this piece: seconds rounded either way gave ±1 frame per piece (L007 extracts: 2328 frames out of 2326)
        # the film window is first re-encoded alone, in one fixed format: a film patched by rendu_partiel.py mixes yuvj420p and yuv420p pieces,
        # and a complex filtergraph cannot reconfigure when the input format changes mid-stream (« Error reinitializing filters », L007 2026-12-06)
        norm = os.path.join(tmp, f'{k:03d}-film.mp4')
        r = subprocess.call(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{max(0, round(a0 * 24) - .25) / 24:.4f}', '-i', film, '-vf', f'setpts=PTS-STARTPTS,fps=24,scale={W}:{H},format=yuv420p,setsar=1', '-frames:v', str(NF),
                             *encodeur.h264(10), '-an', norm])
        if r: print('ERREUR film du morceau', k + 1); return r
        inp = ['-i', norm]; fl = [f'color=c=black:s={W}x{H}:d={d:.3f}:r=24[b0]']
        for i, c in enumerate(LL, 1):
            src = os.path.join(med, c['src']); img = src.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
            # read 2 frames more than shown: a layer read for exactly d ended one frame before its window, and eof_action=pass showed the black
            # under the green on the frame between two tracked layers (L007 plan 9: a black screen 3 times a second, 2026-12-06)
            # and 2 frames before / after its window (2026-12-06: the first frame of each real clip was still black, the green keyed over nothing);
            # safe: the film is keyed ON TOP, a layer only shows through the green of its own screen
            P = 2 / 24; gif = src.lower().endswith('.gif')   # a GIF is shorter than its shot (L008: 3.7 s on an 8 s screen went black): it loops, its start wrapped into its length
            ss = (c['in'] % dur(src)) if gif else c['in']
            inp += (['-loop', '1', '-t', f"{c['d'] + 2 * P + 2 / 24:.3f}"] if img else (['-stream_loop', '-1'] if gif else []) + ['-ss', f"{max(0, ss - P):.3f}", '-t', f"{c['d'] + 2 * P + 2 / 24:.3f}"]) + ['-i', src]
            x, y, w0, h0 = c['rect']; m = round(.06 * max(w0, h0)); x, y, w, h = x - m, y - m, w0 + 2 * m, h0 + 2 * m   # rect + 6 % margin: a fast camera moved the green past the rect (EN plan 84) ; safe, the film is keyed on top
            cr = ''
            if c.get('crop'):   # the crop grows by the same margin (inside the source): the chosen framing lands exactly in the green, its edges are no longer eaten (L007 revue V2: the Reddit post, the articles cut on both sides)
                cx, cy, cw, ch = c['crop']; SW, SH = dims(src); nw, nh = min(SW, round(cw * w / w0)), min(SH, round(ch * h / h0))
                nx, ny = min(max(0, round(cx - (nw - cw) / 2)), SW - nw), min(max(0, round(cy - (nh - ch) / 2)), SH - nh)
                cr = f"crop={nw}:{nh}:{nx}:{ny},"
            fl.append(f"[{i}:v]{cr}scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=24,setpts=PTS-STARTPTS+{c['t'] - P:.3f}/TB[v{i}]")
            fl.append(f"[b{i-1}][v{i}]overlay={x}:{y}:eof_action=pass:enable='gte(t,{c['t'] - P:.3f})*lt(t,{c['t'] + c['d'] + P:.3f})'[b{i}]")
        # the film is normalised first (size, pixel format, timestamps): a film patched by rendu_partiel.py can change its stream parameters
        # in the middle of a window, and a complex filtergraph then fails (« Error reinitializing filters », L007 2026-12-06, a window with no layer)
        NORM = 'setpts=PTS-STARTPTS'
        fl.append(f"[0:v]{NORM},chromakey=0x00ff00:0.18:0.04[k];[b{len(LL)}][k]overlay=0:0:shortest=1[v]")
        enc = ['-frames:v', str(NF), *encodeur.h264(17), '-pix_fmt', 'yuv420p', '-an', part]   # the card when there is one (outils/encodeur.py) : every piece the same encoder
        if not LL: r = subprocess.call(['ffmpeg', '-nostdin', '-y', '-v', 'error'] + inp + ['-vf', NORM] + enc)   # no real clip here: the film as it is
        else: r = subprocess.call(['ffmpeg', '-nostdin', '-y', '-v', 'error'] + inp + ['-filter_complex', ';'.join(fl), '-map', '[v]'] + enc)
        if r: print('ERREUR morceau', k + 1); return r   # numbered from 1, like the progress lines
        print(f'morceau {k + 1}/{n} ({len(LL)} extraits)', flush=True)
    with open(os.path.join(tmp, 'liste.txt'), 'w') as f: f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    r = subprocess.call(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'liste.txt'), '-c', 'copy', out])
    if r: return r
    nb = lambda f: subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().strip(',')
    if nb(out) != nb(film): print(f'ERREUR nombre d’images : film {nb(film)}, incrusté {nb(out)} (image et son décalés)'); return 1   # self-check of the frame-exact pieces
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
    trous(film, out)
    return 0


def trous(film, out, W=160, H=90):
    """Frames where the film's green screen came out black (a real clip missing on that frame): the green of the muted film, black in the result.
    A dark frame of the real clip itself also counts: look at each time listed. (2026-12-06: one black frame at the start of each real clip.)"""
    try: import numpy as np
    except ImportError: print("contrôle des écrans sauté : numpy absent (lancer incruste.py avec ~/lemo-opuscar/.venv/bin/python)"); return
    rd = lambda f: subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    a, b, n, bad = rd(film), rd(out), 0, []
    while True:
        x, y = a.stdout.read(W * H * 3), b.stdout.read(W * H * 3)
        if len(x) < W * H * 3 or len(y) < W * H * 3: break
        x = np.frombuffer(x, np.uint8).reshape(H, W, 3).astype(int); y = np.frombuffer(y, np.uint8).reshape(H, W, 3).astype(int)
        g = (x[..., 1] > 150) & (x[..., 0] < 110) & (x[..., 2] < 110)
        if g.sum() > 12 and (y[g].max(1) < 24).mean() > .6: bad.append(round(n / 24, 2))
        n += 1
    a.kill(); b.kill()
    print(f'contrôle des écrans : {len(bad)} image(s) où le vert est devenu noir' + (' : ' + ' '.join(map(str, bad[:30])) if bad else ''))

if __name__ == '__main__':
    assert layers_in([{'t': 50, 'd': 20, 'in': 5}], 60, 120) == [{'t': 0, 'd': 10, 'in': 15}]   # self-check: a layer cut at a chunk start keeps its source position
    sys.exit(main(sys.argv[1:]))
