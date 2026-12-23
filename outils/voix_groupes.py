"""Voix par groupes de phrases liées (choix de l'oreille, 2026-12-23), pour une chaîne qui a une section [voix] dans son formats.toml.
Sans [voix] : une phrase par fichier et l'effet par défaut, comme avant. phrases.py et phrases_court.py écrivent 03-voix/voix-reglage.json ;
voix.sh (effet) et voix_assembler.py (pauses) le lisent : un ancien épisode, qui n'a pas ce fichier, garde sa voix.
    python3 ~/MyStudio/outils/voix_groupes.py --test
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))


def reglage(ep):   # the channel's [voix] section, None without one
    import duree
    m = re.search(r'/([a-z_]+)/(?:fr|en)/episodes/', os.path.realpath(ep) + '/')
    return duree.table(m[1]).get('voix') if m else None


def grouper(paras, r):   # paras: one list of sentences per line of the script → texts, numbers (from 1) of those that open a paragraph
    textes, ouvre = [], []
    for p in paras:
        g = []
        ouvre.append(len(textes) + 1)
        for x in p:
            if g and (not r or len(g) >= r['phrases_max'] or len(' '.join(g + [x]).split()) > r['mots_max']): textes.append(' '.join(g)); g = []
            g.append(x)
        textes.append(' '.join(g))
    return textes, ouvre


def ecrire(dossier, r, ouvre):
    f = f'{dossier}/voix-reglage.json'
    if r: json.dump(dict(r, ouvre=ouvre), open(f, 'w'), indent=0)
    elif os.path.exists(f): os.remove(f)


if __name__ == '__main__':
    if '--test' not in sys.argv: print(__doc__); sys.exit(0)
    P = [['a b c.', 'd e.', 'f.', 'g.'], ['h ' * 9 + 'h.', 'i.']]; R = dict(phrases_max=3, mots_max=10)
    assert grouper(P, R) == (['a b c. d e. f.', 'g.', 'h ' * 9 + 'h.', 'i.'], [1, 3])
    assert grouper(P, None) == (P[0] + P[1], [1, 5])
    print('voix_groupes.py : test OK')
