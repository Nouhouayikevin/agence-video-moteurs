"""Step 9 (common tool, FR/EN): the real clips of a 9:16 extract. The portrait render (09-export/X-muet.mp4) shows the long film's green screens at new places
(3D shots re-framed, pixel shots zoomed): this finds the pure-green box every 1/3 s (on the picture itself), maps the extract time to the film time
(05-rendu/film/ext.json: hook scenes, then segs) and takes the real clip the long film shows there (05-rendu/reels.json) → 09-export/X-reels.json
for outils/incruste.py. Run from the episode folder with the Lemo venv:  ~/lemo-opuscar/.venv/bin/python ~/MyStudio/outils/verts.py E1   (called by outils/extraits.sh)"""
if __name__ == '__main__' and {'-h', '--help'} & set(__import__('sys').argv[1:]): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import json, os, subprocess, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import episode; os.chdir(episode.trouve()['EP'])
assert len(sys.argv) == 2, 'usage : verts.py E1'
for f in ('05-rendu/film/ext.json', '05-rendu/reels.json', f'09-export/{sys.argv[1]}-muet.mp4'): assert os.path.isfile(f), f'{f} absent'
X = sys.argv[1]; EXT = json.load(open('05-rendu/film/ext.json'))[X]; RL = json.load(open('05-rendu/reels.json'))
W, H, w, h, STEP = 1080, 1920, 270, 480, 1 / 3
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'09-export/{X}-muet.mp4', '-vf', f'fps={1 / STEP},scale={w}:{h}:flags=neighbor', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
def film(te):   # extract time → long-film time (None = a card)
    if te < EXT['hook']['d']:
        sc = [s for s in EXT['hook'].get('scenes', []) if te >= s[2]]
        return sc[-1][1] + te - sc[-1][2] if sc else None
    off = EXT['hook']['d']
    for a, b in EXT['segs']:
        if te < off + b - a: return a + te - off
        off += b - a
def layer(tf):
    L = [c for c in RL['couches'] if c['t'] - .05 <= tf < c['t'] + c['d'] + .05]
    return min(L, key=lambda c: abs(tf - c['t'] - c['d'] / 2)) if L else None
C = []
for i, f in enumerate(F):
    te = i * STEP; g = (f[..., 1] > 200) & (f[..., 0] < 80) & (f[..., 2] < 80)
    if g.sum() < 40: continue
    ys, xs = np.nonzero(g); tf = film(te + STEP / 2); c = layer(tf) if tf is not None else None
    if c is None: print(f'{X} {te:.2f} s : vert sans vrai (film {tf})'); continue
    x0, y0, x1, y1 = xs.min() * W / w, ys.min() * H / h, (xs.max() + 1) * W / w, (ys.max() + 1) * H / h
    t0 = max(0, te - STEP / 2) if not C or C[-1]['t'] + C[-1]['d'] < te - STEP else te   # the first sample of a run starts half a step earlier (no green first frames)
    C.append(dict(src=c['src'], t=round(t0, 3), **{'in': round(c['in'] + (tf - STEP / 2 - c['t']) + (t0 - te + STEP / 2), 3)}, d=round(te + STEP - t0, 3),
                  rect=[int(x0) - 3, int(y0) - 3, int(x1 - x0) + 6, int(y1 - y0) + 6], **({'crop': c['crop']} if 'crop' in c else {}), vol=c.get('vol', 0.0)))
for k, c in enumerate(C):   # run end: the green can last up to one step after the last sample (black frames before a cut, E6 56.08 s); keyed on top, so a longer layer is safe
    nxt = C[k + 1]['t'] if k + 1 < len(C) else 1e9
    if nxt > c['t'] + c['d'] + .01: c['d'] = round(min(c['d'] + STEP, nxt - c['t']), 3)
json.dump(dict(medias=RL['medias'], w=W, h=H, couches=C), open(f'09-export/{X}-reels.json', 'w'), indent=1)
print(X, len(C), 'couches')
