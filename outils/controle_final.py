#!/usr/bin/env python3
"""controle_final.py : LE contrôle de fin d'un épisode, toutes ses vidéos, FR ET EN, en une commande (Studio 2.0, 2026-12-08).
    python3 ~/MyStudio/outils/controle_final.py <épisode FR ou EN> [--complet] [--seulement long E1 LSO2 …]
Rapide (défaut), pour chaque vidéo attendue (longue, extraits de ext.json, LSO1–4) dans chaque langue :
  présente (sinon « envoi incomplet »), durée dans l'intervalle du format (formats.toml), −14 LUFS ±1 et crête vraie ≤ −1 dBTP,
  image et son de même durée, nombre d'images = durée × 24, aucune image figée > 2,5 s, aucun écran noir ou blanc,
  miniature et .srt à côté, dernier sous-titre avant la fin ; par épisode : code avalé par un « // » (commentaires.py), part de notre style (part_style.py).
--complet ajoute (long) : synchro voix/image (synchro.py), bandes à 0,2 s et sauts (bandes_tout.py), sous-titres sur les textes (soustitres.mjs --croise),
  physique 3D (physique.mjs) : leurs sorties dans 07-revue-technique/controle-final/ ; les bandes se regardent ensuite à l'œil.
Écrit <épisode>/07-revue-technique/CONTROLE-FINAL.md par langue. Code 1 s'il reste un KO : jamais « fini » ni envoi à Kev avant 0 KO.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE)
import episode
from bandes_tout import video
VENV = os.path.expanduser('~/lemo-opuscar/.venv/bin/python'); LEMO = os.path.expanduser('~/lemo-opuscar')
STUDIO = os.path.realpath(f'{HERE}/../..')


def run(cmd, cwd=None, timeout=3600):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def probe(f, *a):
    """First number ffprobe gives (it may add an empty field: « 110.000000, »), or 0 when there is none (stream missing)."""
    m = re.search(r'-?\d+(?:\.\d+)?', run(['ffprobe', '-v', 'error', *a, '-of', 'csv=p=0', str(f)])[1])
    return float(m.group()) if m else 0.


def video_ok(name, fmt, m, srt, mini):
    """All fast checks of one finished video -> list of (OK/KO, check, detail)."""
    R = []; add = lambda ok, k, d='': R.append(('OK' if ok else 'KO', k, d))
    c, o = run([sys.executable, f'{HERE}/duree.py', '--verifier', fmt, str(m), '--chaine', next((x for x in Path(m).parts if os.path.exists(f'{STUDIO}/{x}/formats.toml')), 'nan_serieux')]); add(c == 0, 'durée du format', o.strip().splitlines()[-1] if o.strip() else '')
    dv = probe(m, '-select_streams', 'v:0', '-show_entries', 'stream=duration')
    da = probe(m, '-select_streams', 'a:0', '-show_entries', 'stream=duration')
    add(da > 0 and abs(dv - da) < .25, 'image et son de même durée (±0,25 s : le son AAC dépasse toujours un peu)', f'image {dv:.2f} s, son {da:.2f} s')
    n = int(probe(m, '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets'))
    add(abs(n - round(dv * 24)) <= 1, 'nombre d\'images = durée × 24', f'{n} images, attendu {round(dv * 24)}')
    o = run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(m), '-af', 'ebur128=peak=true', '-f', 'null', '-'])[1]
    s = o[o.rfind('Summary'):]; i = re.search(r'I:\s+(-?[\d.]+) LUFS', s); p = re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', s)
    I = float(i.group(1)) if i else 99; P = float(p.group(1)) if p and p.group(1) != '-inf' else 99
    add(abs(I + 14) <= 1, 'volume −14 LUFS', f'{I} LUFS'); add(P <= -1, 'crête vraie ≤ −1 dBTP', f'{P} dBTP')
    o = run(['ffmpeg', '-hwaccel', 'auto', '-threads', '2', '-nostdin', '-hide_banner', '-i', str(m), '-an', '-vf', 'freezedetect=n=0.001:d=2.5,blackdetect=d=0.5', '-f', 'null', '-'])[1]
    fz = re.findall(r'freeze_start: ([\d.]+)', o); bk = re.findall(r'black_start:([\d.]+)', o)
    add(not fz, 'aucune image figée > 2,5 s', ' '.join(fz)); add(not bk, 'aucun écran noir', ' '.join(bk))
    o = run(['ffmpeg', '-hwaccel', 'auto', '-threads', '2', '-nostdin', '-hide_banner', '-i', str(m), '-an', '-vf', 'negate,blackdetect=d=0.2:pic_th=0.9', '-f', 'null', '-'])[1]
    wh = re.findall(r'black_start:([\d.]+)', o); add(not wh, 'aucun écran blanc', ' '.join(wh))
    add(mini is not None, 'miniature à côté', str(mini or ''))
    if srt is None: add(False, '.srt à côté')
    else:
        last = re.findall(r'--> (\d+):(\d+):(\d+),(\d+)', open(srt, encoding='utf-8').read())
        t = (lambda h, mi, se, ms: int(h) * 3600 + int(mi) * 60 + int(se) + int(ms) / 1000)(*last[-1]) if last else 0
        add(bool(last) and t <= max(dv, da) + .05, 'dernier sous-titre avant la fin', f'{t:.2f} s / {max(dv, da):.2f} s')
    return R


def attendues(ep):
    C, N = ep.name.split('-')[0], ep.name; fmt = {'L': 'longue', 'S': 'short', 'F': 'film'}[C[0]]
    T = [('long', fmt, f'{C}/{N}.mp4', f'{C}/{N}.srt', f'{C}/{C}-miniature.jpg', ep)]
    X = json.load(open(ep / '05-rendu/film/ext.json')) if (ep / '05-rendu/film/ext.json').exists() else {}
    T += [(x, 'extrait', f'{C}-Extraits/{x}/{C}-{x}.mp4', f'{C}-Extraits/{x}/{C}-{x}.srt', f'{C}-Extraits/{x}/{C}-{x}-miniature.jpg', ep) for x in X if re.fullmatch(r'E\d', x)]
    T += [(l.name, 'lso', f'{C}-LSO/{l.name}/{C}-{l.name}.mp4', f'{C}-LSO/{l.name}/{C}-{l.name}.srt', f'{C}-LSO/{l.name}/{C}-{l.name}-miniature.jpg', l) for l in sorted(ep.glob('LSO[0-9]'))]
    return T


def lourds(ep, x, src, out):
    """--complet, one video: subtitles over texts, 3D physics (in the browser, slow), saved to files."""
    vert = ep.name[0] == 'S'   # an original short is vertical (9:16) like the extracts
    q = ('v=1' if vert else '') if x == 'long' else f'v=1&ext={x}'; size = [] if x == 'long' and not vert else ['--size', '1080x1920']
    plante = []
    film = str((src if x.startswith('LSO') else ep) / '05-rendu' / 'film')
    for tool, extra in (('soustitres', ['--croise']), ('physique', ['--step', '1'])):
        c, o = run(['node', f'{HERE}/{tool}.mjs', film, *extra, *(['--q', q] if q else []), *size], cwd=LEMO, timeout=7200)
        (out / f'{x}-{tool}.txt').write_text('\n'.join(l for l in o.splitlines() if not re.search(r'waiting|console errors|debug:|note\]', l)))
        if c not in (0, 1): plante.append(f'{x} {tool}')   # 0 clean, 1 something to read ; anything else = the tool crashed : never a silent OK
    return plante


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return 0
    e = episode.trouve(a[0]); seul = a[a.index('--seulement') + 1:] if '--seulement' in a else []; complet = '--complet' in a
    total_ko = 0
    import duree; actives = duree.langues(Path(e['LONG']).parts[-4])   # the channel's active languages (EN paused since 2026-12-14)
    for lang in [l for l in ('fr', 'en') if l in actives]:
        ep = Path(e['LONG'].replace(f"/{e['LANGUE']}/episodes/", f'/{lang}/episodes/'))
        if not ep.is_dir(): print(f'KO : {ep} absent (langues actives : {", ".join(actives)})'); total_ko += 1; continue
        T = [t for t in attendues(ep) if not seul or t[0] in seul]; lignes = []
        def un(t):
            x, fmt, rel, srt, mini, src = t; m = video(ep, rel)
            if not m: return x, [('KO', 'vidéo présente (envoi complet)', f'{rel} absente, ni dans LIVRABLES')]
            return x, [('OK', 'vidéo présente', str(m))] + video_ok(x, fmt, m, video(ep, srt), video(ep, mini))
        with ThreadPoolExecutor(max(2, os.cpu_count() // 2)) as P: res = list(P.map(un, T))
        js = [str(f) for f in sorted(ep.glob('05-rendu/film/*.js')) + sorted(ep.glob('LSO[0-9]/05-rendu/film/*.js'))]
        c, o = run([sys.executable, '-I', f'{STUDIO}/nan_serieux/style-pixel/code/commentaires.py', *js]) if js else (1, 'aucun film')
        res.append(('code', [('OK' if c == 0 else 'KO', 'aucun code avalé par un « // »', o.strip()[-300:])]))
        for arg in ([], ['--extraits']):
            x = ep / '05-rendu/film/ext.json'
            if arg and (not x.exists() or 'segs' not in next(iter(json.load(open(x)).values()))): continue   # no extracts (short), or paper extracts (extraits_papier.py): one style, nothing to measure
            c, o = run([sys.executable, f'{HERE}/part_style.py', str(ep), *arg])
            res.append(('style' + (' extraits' if arg else ''), [('OK' if c == 0 else 'KO', 'part de notre style ≥ minimum', o.strip().splitlines()[-1] if o.strip() else '')]))
        if complet:
            out = ep / '07-revue-technique' / 'controle-final'; out.mkdir(parents=True, exist_ok=True)
            m = video(ep, T[0][2]) if T and T[0][0] == 'long' else None
            if m:
                c, o = run([VENV, f'{HERE}/synchro.py', str(m)], cwd=ep); (out / 'synchro.txt').write_text(o)
                res.append(('synchro', [('OK' if c == 0 else 'KO', 'synchro voix/image', o.strip().splitlines()[-1] if o.strip() else '')]))
            c, o = run([sys.executable, f'{HERE}/bandes_tout.py', str(ep), *seul]); (out / 'bandes.txt').write_text(o)
            res.append(('bandes', [('OK' if c == 0 else 'KO', 'bandes et sauts faits (à regarder)', '07-revue-technique/bandes/')]))
            with ThreadPoolExecutor(2) as P: plantes = sum(P.map(lambda t: lourds(ep, t[0], t[5], out), T), [])
            res.append(('navigateur', [('KO' if plantes else 'OK', 'sous-titres/textes et physique 3D mesurés (à lire)', ('outil planté : ' + ', '.join(plantes)) if plantes else str(out.relative_to(ep)))]))
        ko = sum(s == 'KO' for _, R in res for s, *_ in R); total_ko += ko
        for x, R in res:
            for s, k, d in R:
                if s == 'KO' or k.startswith('vidéo présente'): lignes.append(f'| {x} | {s} | {k} | {d} |')
        rapport = ep / '07-revue-technique' / 'CONTROLE-FINAL.md'; rapport.parent.mkdir(parents=True, exist_ok=True)
        rapport.write_text(f'# {ep.name} ({lang.upper()}) — contrôle final : {ko} KO\n\n`outils/controle_final.py`{" --complet" if complet else ""} ; seules les vidéos et les KO sont listés (le reste est OK).\n\n| Vidéo | État | Contrôle | Détail |\n|---|---|---|---|\n' + '\n'.join(lignes) + '\n')
        print(f'{lang.upper()} : {len(T)} vidéo(s), {ko} KO → {rapport}')
        for x, R in res:
            for s, k, d in R:
                if s == 'KO': print(f'  KO {x} : {k} — {d}')
    return 1 if total_ko else 0


if __name__ == '__main__':
    sys.exit(main())
