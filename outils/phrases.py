"""Étape 3 d'une longue ou d'un film (FR ou EN) : découpe le texte de la voix en une phrase par fichier, pour outils/voix.sh.
    python3 ~/MyStudio/outils/phrases.py          (depuis le dossier de l'épisode, fr/ ou en/)
Lit 02-script/voix-off.md (section « ## Accroche » / « ## Hook » jusqu'aux accroches des extraits x1–x6) et le texte de chaque LSO
(LSOn/02-script/script.md, « ## Le texte » / « ## Text »). Écrit 03-voix/phrases/NNN.txt, x1…x6.txt, texte-envoye.txt, et de même dans LSOn/03-voix/.
Ce qui est propre au sujet vit dans l'épisode, 03-voix/voix_sujet.py (gabarit : outils/gabarit_voix_sujet.py), données seulement :
  PONCT   [(morceau exact du texte d'affichage, même morceau avec ses pauses)]  — FR : ponctuation dite, sans changer un mot (voix/VOIX.md « Débit FR »)
  SAY     {mot: écriture pour l'oreille}  — noms, sigles (une seule passe, le plus long d'abord)
  JEU     {début de phrase: '[tag] '}     — une phrase sur cinq au plus, jamais de chuchotement ni de consigne entre parenthèses
  JEU_LSO {n: {début de phrase: '[tag] '}}
FR : nombres écrits en toutes lettres (nombres_fr.py). EN : nombres gardés en chiffres, sigles avec des points (VOIX.md « Voix maison EN »).
Chaîne avec [voix] dans formats.toml : phrases liées regroupées, une ligne de voix-off.md = un paragraphe (voix_groupes.py).
Refuse : un morceau de PONCT absent du texte, un tag de JEU qui ne trouve pas sa phrase, trop de jeu, une section d'accroches qui n'en a pas 6 (sans la section : longue sans extraits).
"""
import os, re, runpy, sys
if any(a in ('-h', '--help') for a in sys.argv[1:]): print(__doc__); sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import episode, voix_groupes
from nombres_fr import spoken

e = episode.trouve()
if e['LSO'] == '1': sys.exit('ERREUR : lancer depuis le dossier de l\'épisode (pas d\'un LSO) : il fait la longue et ses LSO')
os.chdir(e['EP'])
FR = e['LANGUE'] == 'fr'
R = voix_groupes.reglage(e['EP'])   # [voix] of the channel: linked sentences sent together
d = runpy.run_path('03-voix/voix_sujet.py') if os.path.exists('03-voix/voix_sujet.py') else {}
PONCT, SAY, JEU, JEU_LSO = d.get('PONCT', []), d.get('SAY', {}), d.get('JEU', {}), d.get('JEU_LSO', {})
SPLIT = r'(?<=[.?!…»])\s+(?=[A-ZÀÂÉÈÊÎÔÙ0-9«])' if FR else r'(?<=[.?!…"])\s+(?=[A-Z0-9"])'


def phrases(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(('#', '|', '>', '-', '*')): continue
        out.append([x for x in re.split(SPLIT, line) if x])   # one list per line = one paragraph
    return out


def say(x):
    for a, b in PONCT: x = x.replace(a, b)
    if SAY: x = re.sub('|'.join(re.escape(k) for k in sorted(SAY, key=len, reverse=True)), lambda m: SAY[m.group(0)], x)   # one pass, longest first (bug « Mantissese »)
    return spoken(x) if FR else x


def write(folder, paras, jeu):
    os.makedirs(f'{folder}/phrases', exist_ok=True)
    used = set(); dits = []; sent = [x for p in paras for x in p]
    for x in sent:
        k = next((k for k in jeu if x.startswith(k)), None)
        if k: used.add(k)
        t = (jeu[k] if k else '') + say(x); dits.append(t)
    it = iter(dits); lines, ouvre = voix_groupes.grouper([[next(it) for _ in p] for p in paras], R)
    voix_groupes.ecrire(folder, R, ouvre)
    for i, t in enumerate(lines, 1):
        open(f'{folder}/phrases/{i:03d}.txt', 'w', encoding='utf-8').write(t + '\n')
    open(f'{folder}/texte-envoye.txt', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    assert not set(jeu) - used, f'jeu sans phrase : {set(jeu) - used}'
    assert len(used) * 5 <= len(sent) + 4, 'trop de jeu (une phrase sur cinq au plus)'
    print(folder, len(sent), 'phrases en', len(lines), 'fichiers,', len(used), 'avec jeu')


src = open('02-script/voix-off.md', encoding='utf-8').read()
A, X = ('## Accroche\n', '## Accroches des 6') if FR else ('## Hook\n', '## Extract hooks')
assert A in src, f'02-script/voix-off.md doit avoir « {A.strip()} »'
body, _, extra = src.split(A)[1].partition(X)   # no hooks section = a long without extracts
assert all(a in body for a, _ in PONCT), f'PONCT absent du texte : {[a for a, _ in PONCT if a not in body]}'
write('03-voix', phrases(body), JEU)
xs = re.findall(r'^(x\d) ?: (.+)$', extra, re.M); assert len(xs) == (6 if extra else 0), f'6 accroches x1–x6 attendues, trouvé {len(xs)}'
for k, line in xs:
    open(f'03-voix/phrases/{k}.txt', 'w', encoding='utf-8').write(say(line.strip()) + '\n')
T0, T1 = ('## Le texte', '## Les plans') if FR else ('## Text', '## Plans')
for n in range(1, 10):
    f = f'LSO{n}/02-script/script.md'
    if not os.path.exists(f): continue
    s = open(f, encoding='utf-8').read()
    assert T0 in s, f'{f} : section « {T0} » absente'
    write(f'LSO{n}/03-voix', phrases(s.split(T0)[1].split(T1)[0]), JEU_LSO.get(n, {}))
