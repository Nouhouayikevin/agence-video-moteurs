"""pret_a_presenter.py : un épisode peut-il être présenté à Kev pour son OK final ? (Kev, 2026-12-09 : « tout ça doit être fait avant de me les présenter »)
    python3 ~/MyStudio/outils/pret_a_presenter.py <épisode FR ou EN>     → « prêt » (code 0) ou la liste de ce qui manque (code 1)
    python3 ~/MyStudio/outils/pret_a_presenter.py --hook                  → crochet PreToolUse de Claude Code sur SendUserFile : bloque (code 2)
        l'envoi d'une vidéo finale d'épisode (.mp4 dont le nom commence par le code, copies téléphone comprises) tant que l'épisode n'est pas prêt.
Prêt = 07-revue-technique/CHECKLIST.md sans case vide ni « [NON] » (FR et EN), la dernière REVUE-EXTERNE-V<n>.md à « GRAVE : 0 »,
ETAT.md (FR et EN) plus récent que la dernière vidéo rendue. --test : auto-contrôle.
"""
import json, re, sys
from pathlib import Path

def racine(p):   # the episode folder containing path p (…/episodes/<CODE>-<slug>), or None
    m = re.search(r'^(.*/[a-z_]+/(?:fr|en)/episodes/[A-Z]\d{3}-[^/]+)', str(p))   # any channel folder
    return Path(m.group(1)) if m else None

def manque(ep):
    ep = Path(ep).resolve(); fr = Path(str(ep).replace('/en/episodes/', '/fr/episodes/')); en = Path(str(fr).replace('/fr/episodes/', '/en/episodes/')); out = []
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import duree   # only the channel's active languages
    for d in [x for x, l in ((fr, 'fr'), (en, 'en')) if l in duree.langues(fr.parts[-4])]:
        c = d / '07-revue-technique' / 'CHECKLIST.md'
        if not c.exists(): out.append(f'{d.parent.parent.name} : CHECKLIST.md absente'); continue
        t = c.read_text(encoding='utf-8'); v = len(re.findall(r'^\[ \]', t, re.M)); n = len(re.findall(r'^\[NON\]', t, re.M))
        if v or n: out.append(f'{d.parent.parent.name} : checklist incomplète ({v} case(s) vide(s), {n} « NON »)')
        vids = [f.stat().st_mtime for f in d.rglob('*.mp4')]; e = d / 'ETAT.md'
        if vids and e.exists() and e.stat().st_mtime < max(vids): out.append(f'{d.parent.parent.name} : ETAT.md plus vieux que la dernière vidéo rendue')
    rev = sorted((f for f in (fr / '07-revue-technique').glob('REVUE-EXTERNE-V*.md') if re.fullmatch(r'REVUE-EXTERNE-V\d+\.md', f.name)), key=lambda f: int(re.findall(r'V(\d+)', f.name)[0]))
    if not rev: out.append('aucune revue externe des vidéos (REVUE-EXTERNE-V<n>.md)')
    else:
        g = re.search(r'GRAVE\s*:\s*(\d+)', rev[-1].read_text(encoding='utf-8'))
        if not g or int(g.group(1)) > 0: out.append(f'{rev[-1].name} : pas à « GRAVE : 0 »')
    return out

VID = ('.mp4', '.mov', '.mkv', '.webm', '.m4v')
EPS = Path.home() / 'MyStudio' / 'nan_serieux'

def hook():   # fail closed: any error refuses the send
    try:
        d = json.load(sys.stdin); files = (d.get('tool_input') or {}).get('files') or []
        eps = {}
        for f in files:
            n = Path(str(f)).name
            if not n.lower().endswith(VID): continue
            m = re.search(r'(?<![A-Za-z0-9])([LFS]\d{3})(?![0-9])', n, re.I)
            if not m: continue   # a video with no episode code is not a deliverable (tests, references)
            ch = re.search(r'/(nan_serieux_science|nan_serieux|youdhateithere)/', str(Path(str(f)).resolve()))   # each channel numbers its own episodes (Kev, 2026-12-16) : the channel comes from the path,
            root = EPS.parent / (ch.group(1) if ch else 'nan_serieux')   # but the episode is still looked up under the studio root, never taken from the given path
            hits = sorted((root.resolve() / 'fr' / 'episodes').glob(m.group(1).upper() + '-*'))
            if len(hits) != 1: raise ValueError(f'vidéo {n} : épisode {m.group(1).upper()} introuvable ou ambigu')
            ep = hits[0]
            eps[str(ep)] = ep
        bad = [x for ep in eps.values() for x in manque(ep)]
    except Exception as e:
        bad = [f'contrôle impossible ({e})']
    if bad:
        print('VERROU (règle de Kev) : vidéos finales pas présentables, envoi refusé :\n- ' + '\n- '.join(bad), file=sys.stderr); sys.exit(2)

def _test():
    import tempfile, os
    b = Path(tempfile.mkdtemp()); ep = b / 'nan_serieux/fr/episodes/L999-x'; en = b / 'nan_serieux/en/episodes/L999-x'
    for d in (ep, en): (d / '07-revue-technique').mkdir(parents=True); (d / '07-revue-technique/CHECKLIST.md').write_text('[x] a\n[NON] b\n'); (d / 'ETAT.md').write_text('x')
    assert any('NON' in m for m in manque(ep)) and any('revue externe' in m for m in manque(ep))
    for d in (ep, en): (d / '07-revue-technique/CHECKLIST.md').write_text('[x] a\n')
    (ep / '07-revue-technique/REVUE-EXTERNE-V1.md').write_text('**GRAVE : 0**')
    assert manque(ep) == [], manque(ep)
    assert racine(ep / '09-export/L999-E1.mp4') == ep
    print('pret_a_presenter.py : test OK')

if __name__ == '__main__':
    a = sys.argv[1:]
    if {'-h', '--help'} & set(a): print(__doc__); raise SystemExit
    if '--test' in a: _test(); raise SystemExit
    if '--hook' in a: hook(); raise SystemExit
    m = manque(a[0]) if a else sys.exit(__doc__)
    print('prêt' if not m else 'PAS PRÊT :\n- ' + '\n- '.join(m)); sys.exit(1 if m else 0)
