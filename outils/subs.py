# Étape 5 (outil commun, longue FR/EN ; lancé par build_long.sh) — sous-titres : mots du script validé (02-script/voix-off.md, orthographe exacte, chiffres en chiffres) + temps de whisper (03-voix/mots.json) → film/subs.json
# Les deux listes ne font pas la même longueur (whisper écrit « 5,00$ » pour « 5 000 dollars ») : on les aligne mot à mot (difflib),
# et les mots du script sans équivalent prennent un temps réparti entre leurs voisins.
import sys
if __name__ == '__main__' and {'-h', '--help'} & set(sys.argv[1:]): print(''.join(l[2:] for l in open(__file__) if l.startswith('# '))); raise SystemExit   # quick help: the header comments, nothing run
import json, re, difflib
import os, sys; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import episode; E = episode.trouve(); os.chdir(E['EP'])   # common tool: the episode comes from the folder
t = [s for s in json.load(open('03-voix/mots.json'))['transcription'] if s['text'].strip() and re.search(r'\w', s['text'])]
sw = []
SCRIPT = [l for l in re.split(r'\n## (?:Accroches|Extract hooks)', open('02-script/voix-off.md').read())[0].splitlines() if l.strip() and l[0] not in '#>']   # le script validé (chiffres en chiffres), pas le texte envoyé à la voix (chiffres en lettres)
for w in (' '.join(SCRIPT).replace('"', "'") if E['LANGUE'] == 'en' else ' '.join(SCRIPT)).split():   # EN: font.js has no « " » glyph (STYLE §9), quotes shown as ' ; ponctuation isolée (« : ? ») collée au mot voisin
    if not re.search(r'\w', w):
        if w == '«': sw.append(w); continue
        sw[-1] += ' ' + w; continue
    if sw and sw[-1] == '«': sw[-1] = '« ' + w; continue
    sw.append(w)
norm = lambda s: re.sub(r'[^\w]', '', s.lower())
A, B = [norm(x['text']) for x in t], [norm(x) for x in sw]
T = [None] * len(sw)
for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
    if op == 'equal':
        for k in range(a2 - a1): T[b1 + k] = t[a1 + k]['offsets']['from'] / 1000
    elif b2 > b1 and a2 > a1:   # remplacé : les mots du script se partagent le temps des mots entendus
        s0, s1 = t[a1]['offsets']['from'] / 1000, t[a2 - 1]['offsets']['to'] / 1000
        for k in range(b2 - b1): T[b1 + k] = s0 + (s1 - s0) * k / (b2 - b1)
for i in range(len(T)):          # inséré (aucun mot entendu en face) : après le mot d'avant
    if T[i] is None: T[i] = (T[i - 1] if i else 0) + .15
bad = sum(b < a - .01 for a, b in zip(T, T[1:]))   # whisper recule parfois d'un mot (horodatage) : on garde l'ordre, jamais un temps qui recule
for i in range(1, len(T)): T[i] = max(T[i], T[i - 1])
assert bad < 20, f'{bad} temps non croissants : alignement à revoir'
words = [dict(t=round(a, 3), w=b) for a, b in zip(T, sw)]
FIN = json.load(open('04-decoupage/decoupage.json'))['duree_voix']
words = [x for x in words if x['t'] < FIN]
PETIT = re.compile(r'^(le|la|les|l|un|une|des|de|du|d|au|aux|à|a|et|ou|en|dans|sur|sous|par|pour|avec|sans|ses|son|sa|mes|mon|ma|tes|ton|ta|nos|vos|leur|leurs|ce|cet|cette|ces|qui|que|qu|ne|n|se|s|y|il|elle|on|je|tu|j|c|est|the|an|of|in|on|at|to|for|and|or|but|with|by|from|his|her|my|your|its|their|is|are|was|this|that|next|no|not)$')
# découpe en morceaux d'une ligne : coupe après ponctuation forte, ou si > 50 caractères
cues, cur = [], []
for i, x in enumerate(words):
    cur.append(x)
    txt = ' '.join(y['w'] for y in cur)
    nxt = words[i + 1]['w'] if i + 1 < len(words) else ''
    if re.search(r'[.?!»]$', x['w']) or re.search(r'[,:…]$', x['w']) and len(txt) > 28 or len(txt + ' ' + nxt) > 56 or not nxt:
        cut = len(txt + ' ' + nxt) > 56 and nxt and not re.search(r'[.?!»,:…]$', x['w'])
        carry = []
        while cut and len(cur) > 2 and PETIT.match(norm(cur[-1]['w'])): carry.insert(0, cur.pop())   # never end a line on a small word (« …exactement la », « …of the »): they open the next one (revue V2)
        cues.append(dict(t0=cur[0]['t'], text=' '.join(y['w'] for y in cur))); cur = carry
for c in cues[1:][::-1]:         # un morceau trop court rejoint le précédent
    i = cues.index(c)
    if len(c['text']) < 12 and len(cues[i - 1]['text']) + len(c['text']) < 60 and not re.search(r'[.?!»]$', cues[i - 1]['text']): cues[i - 1]['text'] += ' ' + c['text']; cues.pop(i)   # jamais deux phrases dans un même sous-titre
i = 0                            # un morceau affiché moins de 0,6 s (« Un. Deux. », whisper qui colle deux mots) est illisible : il rejoint son voisin, même s'il y a deux phrases
while i < len(cues):
    d = (cues[i + 1]['t0'] if i + 1 < len(cues) else FIN) - cues[i]['t0']
    if d >= .6 or len(cues) == 1: i += 1; continue
    j = i - 1 if i and (i + 1 == len(cues) or not re.search(r'[.?!»…]$', cues[i - 1]['text'])) else i + 1   # la fin d'une phrase coupée rejoint son début ; sinon la phrase suivante
    a, b = sorted((i, j)); cues[a]['text'] += ' ' + cues[b]['text']; cues.pop(b); i = max(a - 1, 0)
json.dump(dict(words=words, cues=cues), open('05-rendu/film/subs.json', 'w'), ensure_ascii=False, indent=0)
print(len(words), len(cues), max(len(c['text']) for c in cues)); [print(round(c['t0'], 2), c['text']) for c in cues[:8]]
