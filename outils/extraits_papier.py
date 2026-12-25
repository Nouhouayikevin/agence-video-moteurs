"""Étape 9 d'une histoire en papier : les extraits 9:16. Lit 09-export/extraits_sujet.py, écrit 05-rendu/film/ext.json, 09-export/E*-son.wav et 09-export/<CODE>-E*.srt ;
ensuite : bash outils/extraits.sh E1 … (le film s'ouvre avec ?ext=E1, recadré par 05-rendu/film/vertical.js).
    ~/lemo-opuscar/.venv/bin/python ~/MyStudio/outils/extraits_papier.py          (depuis l'épisode, après calage.py, son.py et les voix x1…)
EX = {'E1': dict(voix='x1', texte='la phrase affichée', scenes=[(instant du film, durée), …], choc=[['MOT', instant, ligne 0|1, rose 0|1], …],
                 passages=[('premiers mots', 'premiers mots de la phrase QUI SUIT', à partir de cet instant du film), …], cadre={'mots du plan': [décalage, zoom]},
                 notes=[(html, 'début du sous-titre', décalage, durée, y, taille, 1 = carte de papier), …], chocfin=fin de la phrase affichée, joint=silence après l'accroche (0,22 s)), …}
Refuse : des mots introuvables, une accroche plus longue que ses scènes, un extrait au-dessus du maximum de formats.toml."""
import json, os, re, runpy, subprocess, sys, tempfile, unicodedata
if {'-h', '--help'} & set(sys.argv[1:]): print(__doc__); sys.exit(0)
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import duree
SR = 48000; CODE = os.path.basename(os.getcwd()).split('-')[0]; W = os.path.expanduser('~/whisper.cpp'); db = lambda x: 10 ** (x / 20)
norm = lambda s: re.sub(r'[^a-z0-9]', '', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn'))
EX = runpy.run_path('09-export/extraits_sujet.py')['EX']; C = json.load(open('05-rendu/film/cues.json')); MAX = duree.table(os.path.realpath('.').split('/')[-4])['extrait']['max']
PLANS = json.load(open('04-decoupage/decoupage.json'))['plans']
S, DEB = '', {}
for t, w in C['mots']: DEB[len(S)] = t; S += norm(w)
def dit(bout, apres):
    q, i = norm(bout), -1
    while (i := S.find(q, i + 1)) >= 0:
        if i in DEB and DEB[i] >= apres - .05: return DEB[i]
    sys.exit(f'introuvable dans la voix après {apres} s : {bout}')
def lit(f):
    x, r = sf.read(f, dtype='float32'); x = x if x.ndim > 1 else np.repeat(x[:, None], 2, 1)
    return x if r == SR else np.stack([np.interp(np.arange(int(len(x) * SR / r)) * r / SR, np.arange(len(x)), c) for c in x.T], 1).astype(np.float32)
MIX, FOND = lit(f'06-son/{CODE}-mix.wav'), lit('06-son/sans-voix.wav'); VO, rv = sf.read('04-decoupage/voix-montage.wav')
def creux(t, avant, apres):   # the quietest instant of the voice around t : where to cut
    h = rv // 100; a = int((t - avant) * 100); e = [np.sqrt(np.mean(VO[max(0, i * h - 2 * h):i * h + 2 * h] ** 2)) for i in range(a, int((t + apres) * 100))]; m = min(e) * 1.5 + 1e-4
    k = [i for i, x in enumerate(e) if x <= m]; return (a + k[len(k) // 2]) / 100
def mots_de(f):
    d = tempfile.mkdtemp(); subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', f, '-ar', '16000', d + '/v.wav'], check=True)
    subprocess.run([W + '/build/bin/whisper-cli', '-m', W + '/models/ggml-large-v3-turbo-q5_0.bin', '-l', 'fr', '-nfa', '-dtw', 'large.v3.turbo', '-ojf', '-of', d + '/o', '-f', d + '/v.wav'], check=True, capture_output=True); n = 0; L = []
    for x in [x for s in json.loads(open(d + '/o.json', encoding='utf-8', errors='replace').read())['transcription'] for x in s['tokens'] if not x['text'].startswith('[_') and x['t_dtw'] >= 0]: L.append((n, x['t_dtw'] / 100)); n += len(norm(x['text']))
    return L, max(n, 1)
def morceaux(texte, n=42):   # short subtitles, cut on punctuation first, never a lone word
    out = []
    for p in re.findall(r'[^.?!,]+[.?!,]+\s*|[^.?!,]+$', texte):
        if out and len(out[-1]) + len(p) <= n and out[-1].strip()[-1] not in '.?!': out[-1] += p; continue
        w = p.split(); k = -(-len(p) // n); cible = len(p) / k; cur = ''
        for x in w:
            if cur and len(cur) + len(x) / 2 > cible: out.append(cur); cur = ''
            cur += x + ' '
        if out and len(cur) < 8: out[-1] += cur
        elif cur: out.append(cur)
    return [x.strip() for x in out]
niveau = lambda x: 20 * np.log10(np.sqrt((x[:len(x) // (SR // 50) * (SR // 50), 0].reshape(-1, SR // 50) ** 2).mean(1)) + 1e-6)   # dB, one value every 0.02 s
fondu = lambda x, a=.02, b=.02: x * np.minimum(1, np.minimum((np.arange(len(x)) + 1) / (a * SR), (len(x) - np.arange(len(x))) / (b * SR)))[:, None].astype(np.float32)
hms = lambda t: f'{int(t // 3600):02}:{int(t // 60 % 60):02}:{int(t % 60):02},{round(t % 1 * 1000) % 1000:03}'
ext = {}
for nom, e in EX.items():
    f = f'03-voix/phrases/{e["voix"]}.wav'; v = lit(f); q = np.flatnonzero(niveau(v) > niveau(v).max() - 25) * SR // 50; v = v[max(0, q[0] - SR // 50):q[-1] + SR // 50 + SR // 12]; v = v * db(-20) / np.sqrt(np.mean(v[np.abs(v) > 1e-2] ** 2)); d0 = q[0] / SR - .02
    A = .25; H = round((A + len(v) / SR + e.get('joint', .22)) * 24) / 24
    if sum(d for _, d in e['scenes']) < H: sys.exit(f'{nom} : accroche de {H:.2f} s, scènes de {sum(d for _, d in e["scenes"]):.2f} s seulement')
    segs, son, o = [], [], 0
    for a, d in e['scenes']:
        d = min(d, H - o)
        if d > .02: pl = next(p for p in PLANS if p['debut'] - .01 <= a < p['fin']); segs.append(dict(o=round(o, 4), a=a, d=round(pl['debut'] + .01, 3), f=round(pl['fin'] - .03, 3), accroche=1)); son.append(fondu(FOND[int(a * SR):int(a * SR) + round(d * SR)])); o += d
    acc = np.concatenate(son)[:round(H * SR)]; acc = np.pad(acc, ((0, round(H * SR) - len(acc)), (0, 0))); j = int(A * SR); acc[j:j + len(v)] += v[:len(acc) - j]
    L, n = mots_de(f); subs, k = [], 0
    for x in morceaux(e['texte']): p = k / len(norm(e['texte'])) * n; t = max((t for i, t in L if i <= p + 1), default=0); subs.append(dict(t0=round(A - .05 if not k else t - d0 + A - .05, 3), text=x)); k += len(norm(x))
    son, cues, T = [acc], list(subs), H
    for deb, suite, apres in e['passages']:
        t0 = dit(deb, apres); a = creux(t0, .22, .02); t1 = dit(suite, t0 + 1) if suite != '@FIN' else 0; fin = creux(t1, .4, .02) if t1 else C['mots'][-1][0] + 1.0; a = round(a * 24) / 24; b = a + round((fin - a) * 24) / 24; segs.append(dict(o=round(T, 4), a=a, d=round(t0 - .07, 3), f=round(t1 - .09, 3) if t1 else 1e6)); son.append(fondu(MIX[round(a * SR):round(b * SR)], .012, .03))
        if T == H and niveau(acc[-SR // 4:]).min() < -46: n = SR // 2; acc[-n:] += FOND[round(a * SR) - n:round(a * SR)] * np.linspace(0, 1, n)[:, None].astype(np.float32)   # music paused under the end of the hook: the next passage's music comes in early
        for c, s1 in zip(C['cues'], [c['t0'] for c in C['cues'][1:]] + [C['duree']]):   # a subtitle over a cut keeps only the words heard
            if s1 <= a + .05 or c['t0'] >= b - .1 or not c['text']: continue
            x = c['text'] if c['t0'] >= a - .02 and s1 <= b + .4 else ' '.join(w for t, w in C['mots'] if max(a, c['t0'] - .06) <= t < min(b - .05, s1 - .06))
            if x: cues.append(dict(t0=round(max(T, c['t0'] - a + T), 3), text=x[0].upper() + x[1:] if c['t0'] <= a + .3 else x))
        T += b - a
    if T > MAX: sys.exit(f'{nom} : {T:.1f} s, maximum {MAX} s')
    x = np.concatenate(son); T = min(T, round((np.flatnonzero(niveau(x) > -46)[-1] / 50 + .35) * 24) / 24); x = x[:round(T * SR)]; x[-SR // 20:] *= np.linspace(1, 0, SR // 20)[:, None]   # no dead silence at the end
    sf.write(f'09-export/{nom}-son.wav', x * min(1, .98 / np.abs(x).max()), SR, subtype='FLOAT')
    def note(html, bout, dec, dur, y, taille, carte=0):   # anchored on the subtitle that starts with these words
        a = next((c['t0'] for c in cues if c['text'].startswith(bout)), None)
        if a is None: sys.exit(f'{nom} : note sans sous-titre « {bout} »')
        return [html, round(a + dec, 3), round(min(T, a + dec + dur), 3), y, taille, carte]
    ext[nom] = dict(notes=[note(*n) for n in e.get('notes', [])], **({'chocfin': e['chocfin']} if 'chocfin' in e else {}), dur=round(T, 4), seg=segs, subs=cues, choc=e['choc'], cadre=e.get('cadre', {}))
    open(f'09-export/{CODE}-{nom}.srt', 'w').write('\n'.join(f'{i}\n{hms(c["t0"])} --> {hms(cues[i]["t0"] - .01 if i < len(cues) else T)}\n{c["text"]}\n' for i, c in enumerate(cues, 1)))
    print(f'{CODE}-{nom} : {T:.1f} s (accroche {H:.1f} s, voix {cues[0]["t0"]:.2f} s)', [round(s['a'], 1) for s in segs]); print('   ', ' | '.join(c['text'] for c in cues))
json.dump(ext, open('05-rendu/film/ext.json', 'w'), ensure_ascii=False, indent=1)
