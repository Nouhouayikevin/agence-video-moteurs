"""Test « mais / donc » d'un script (méthode des créateurs de South Park, Kev 2026-12-08 ; GUIDE-MAISON §3 ter, « Les astuces d'écriture »).
Entre deux temps de l'histoire, le lien doit être « mais » (un obstacle, un retournement) ou « donc » (la conséquence), jamais « et puis » (une liste).
    python3 ~/MyStudio/outils/mais_donc.py <script.md> [<voix-off.md>]
1. LA CHAÎNE (astuce d'écriture pour toutes les vidéos à venir, choix de Kev : un repère, jamais bloquant) : script.md a une section « ## Les temps (mais / donc) » : l'histoire en une ligne par temps, comme les créateurs de South Park
   l'écrivent au tableau ; chaque ligne après la première commence par MAIS ou DONC (EN : BUT / SO / THEREFORE). Une ligne « ET PUIS » ou sans lien = un passage peut-être plat, à relire. Code toujours 0.
2. LE REPÈRE (jamais bloquant) : dans la voix-off, chaque temps de 4 phrases (~15 à 20 s) sans aucun « mais / donc » ni question est listé, à relire :
   le lien peut être sous-entendu (« Ils ouvrent le garage. Sur le tableau… » est un MAIS muet) ; seuls les « et puis » explicites sont à réécrire presque toujours.
"""
import re, sys

MAIS = r"\b(mais|sauf que|pourtant|seulement|or|sauf qu'|problème|par contre|en fait|sauf|but|except|however|yet|problem|turns out)\b"
DONC = r"\b(donc|alors|du coup|résultat|si bien que|c'est pour ça|c'est pourquoi|ce qui|à cause|parce que|so|therefore|which means|that's why|because|as a result)\b"
PUIS = r"\b(et puis|puis|ensuite|après ça|après,|et après|and then|then|next|after that)\b"


def analyse(texte):
    corps = re.split(r'\n## (?:Accroches|Extract hooks)', texte)[0]   # the extract hooks are separate shorts
    paras = [p.strip() for p in re.split(r'\n\s*\n', corps) if p.strip() and not p.lstrip().startswith(('#', '>', '|', '-', '('))]
    out = []   # one beat = 4 sentences (~15-20 s of voice) inside a paragraph: a whole chapter is too big to judge at once
    for p in paras:
        ph = [x for x in re.split(r'(?<=[.?!…»])\s+', p.replace('\n', ' ')) if x.strip()]
        for k in range(0, len(ph), 4):
            g = ' '.join(ph[k:k + 4]); low = g.lower()
            out.append(dict(n=len(out) + 1, debut=g[:70], mais=len(re.findall(MAIS, low)), donc=len(re.findall(DONC, low)),
                            puis=re.findall(PUIS, low), mots=len(g.split())))
    return out


def temps(texte):
    """The beat chain of script.md: (ok, lines, faults)."""
    m = re.search(r'(?:^|\n)## Les temps[^\n]*\n(.*?)(?=\n## |\Z)', texte, re.S)
    if not m: return False, [], ['section « ## Les temps (mais / donc) » absente de script.md']
    L = [re.sub(r'^\s*(?:[-*]|\d+[.)])\s*', '', l).strip() for l in m.group(1).splitlines() if re.match(r'\s*(?:[-*]|\d+[.)])\s', l)]
    bad = [f'temps {i + 1} : « {l[:60]} » ne commence pas par MAIS ou DONC' for i, l in enumerate(L) if i and not re.match(r'(MAIS|DONC|BUT|SO|THEREFORE)\b', l)]
    if len(L) < 4: bad.append(f'{len(L)} temps seulement : une histoire en a au moins 4')
    return not bad, L, bad


def main(a):
    if not a or a[0] in ('-h', '--help'): print(__doc__); return 0
    ok, L, bad = temps(open(a[0], encoding='utf-8').read())
    print(f"Les temps : {len(L)} ({sum(l.startswith(('MAIS', 'BUT')) for l in L)} MAIS, {sum(l.startswith(('DONC', 'SO', 'THEREFORE')) for l in L)} DONC)" + ('' if ok else ' — à relire'))
    for x in bad: print('  à relire :', x)
    if len(a) > 1:
        R = analyse(open(a[1], encoding='utf-8').read())
        plats = [r for r in R if r['mots'] >= 20 and r['mais'] + r['donc'] == 0 and '?' not in r['debut']]
        for r in R:
            if r['puis']: print(f"  « {' / '.join(r['puis'])} » à réécrire en mais/donc : §{r['n']} {r['debut']}…")
        print(f"Repère voix-off : {len(R)} temps de 4 phrases, {sum(len(r['puis']) for r in R)} et-puis, {len(plats)} sans mais/donc explicite (à relire, pas une faute)")
    return 0   # a writing aid, never a gate (Kev, 2026-12-08)


def _test():
    t = "Il crée une marque, et puis il cherche des clients, et puis il attend, et puis rien de spécial ne se passe pendant des mois entiers.\n\nIl crée une marque. Mais personne n'achète. Donc il change tout, mais la banque dit non, alors il vend sa voiture pour tenir un mois."
    R = analyse(t); assert R[0]['mais'] + R[0]['donc'] == 0 and len(R[0]['puis']) == 3, R[0]; assert R[1]['mais'] == 2 and R[1]['donc'] == 2, R[1]
    ok, L, bad = temps("# x\n## Les temps (mais / donc)\n1. Il crée une marque.\n2. MAIS personne n'achète.\n3. DONC il baisse ses prix.\n4. ET PUIS il attend.\n## Suite\n")
    assert not ok and len(L) == 4 and 'temps 4' in bad[0], bad
    ok, L, bad = temps("## Les temps\n- A\n- MAIS b\n- DONC c\n- MAIS d\n"); assert ok, bad
    print('mais_donc.py : test OK')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--test']: _test(); sys.exit(0)
    sys.exit(main(sys.argv[1:]))
