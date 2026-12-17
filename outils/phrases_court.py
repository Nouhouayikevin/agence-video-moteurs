"""Step 3 for a short (S, LSO): splits the « ## Texte » section of <episode>/02-script/script.md into one file per sentence
(<episode>/03-voix/phrases/NNN.txt) for gen.sh, numbers spelled out in French (same rules as the long videos), voice acting read from the
script's « **Jeu de la voix** » line ; EN channel (path …/en/…): digits kept, text read from 02-script/voix-off.md when script.md has no « ## Texte » (`[tag]` sur « début de phrase… »). Writes texte-envoye.txt. Usage: python3 outils/phrases_court.py <episode dir>
Series « Attends, quoi ? » (Kev 2026-12-17): the section may be « ## Le texte », a table « | n | AMI or THÉO | texte | jeu | » ; THÉO's sentences are listed in
03-voix/locuteurs.txt (« 002 theo »), read by voix.sh (profile VOIX_PROFIL_THEO). Optional 03-voix/voix_sujet.py: SAY {mot: écriture pour l'oreille}."""
if __import__('sys').argv[1:2] in (['-h'], ['--help']): print(__doc__); raise SystemExit   # quick help: the docstring, nothing run
import re, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from nombres_fr import spoken
ep = sys.argv[1]
src = open(f'{ep}/02-script/script.md', encoding='utf-8').read()
EN = '/en/' in os.path.abspath(ep)   # the EN channel: numbers stay in digits (voix/VOIX.md « Voix maison EN »)
if EN: spoken = lambda x: x
H = next((h for h in ('## Texte', '## Le texte') if h in src), None)
if H: body = src.split(H)[1].split('\n## ')[0]
else:   # the EN channel writes its text in 02-script/voix-off.md ; a line in [brackets] is a sound note, not voice
    assert EN and os.path.exists(f'{ep}/02-script/voix-off.md'), f'{ep}/02-script/script.md : section « ## Texte » ou « ## Le texte » absente'
    H, body = 'voix-off.md', '\n' + open(f'{ep}/02-script/voix-off.md', encoding='utf-8').read()
jeu = {m[1].rstrip('…. '): m[0] + ' ' for m in re.findall(r'`(\[[^\]]+\])` sur « ([^»]+) »', src)}
SAY = __import__('runpy').run_path(f'{ep}/03-voix/voix_sujet.py').get('SAY', {}) if os.path.exists(f'{ep}/03-voix/voix_sujet.py') else {}
SPLIT = r'(?<=[.?!…»])\s+(?=[A-ZÀÂÉÈÊÎÔÙÅ0-9«])'
sent, theo = [], []
for line in body.splitlines()[1:]:
    line = line.strip()
    row = re.match(r'^\| *\d+ *\| *(AMI|THÉO) *\| *(.+?) *\| .*\|$', line)   # the series table: who speaks, then the text
    if row:
        parts = [x for x in re.split(SPLIT, row[2]) if x]
        if row[1] == 'THÉO': theo += range(len(sent) + 1, len(sent) + 1 + len(parts))
        sent += parts
    elif line and not line.startswith(('#', '(', '|', '**', '[')):   # '**' : the word count line under the table
        sent += [x for x in re.split(SPLIT, line) if x]
assert sent, f'{ep} : aucune phrase dans « {H} »'
say = lambda x: re.sub('|'.join(re.escape(k) for k in sorted(SAY, key=len, reverse=True)), lambda m: SAY[m.group(0)], x) if SAY else x
os.makedirs(f'{ep}/03-voix/phrases', exist_ok=True)
open(f'{ep}/03-voix/texte-envoye.txt', 'w', encoding='utf-8').write('\n'.join(sent) + '\n')
used = set()
for i, x in enumerate(sent, 1):
    k = next((k for k in jeu if x.startswith(k)), None)
    if k: used.add(k)
    open(f'{ep}/03-voix/phrases/{i:03d}.txt', 'w', encoding='utf-8').write((jeu[k] if k else '') + spoken(say(x)) + '\n')
assert used == set(jeu), set(jeu) - used
open(f'{ep}/03-voix/locuteurs.txt', 'w').write(''.join(f'{i:03d} theo\n' for i in theo))
print(ep, len(sent), 'phrases,', len(used), 'avec jeu,', len(theo), 'de Théo')
