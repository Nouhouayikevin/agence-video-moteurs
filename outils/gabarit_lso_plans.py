# LSOn/04-decoupage/plans.py — les plans d'un LSO, calés sur sa voix par outils/lso_decoupage.py (depuis LSOn/). Un LSO est un vrai short à lui
# (PRODUCTION.md « Les formats ») : son univers, sa voix, ses plans ; il ne reprend pas la longue et n'en parle pas. Durée : formats.toml (lso).
# PLANS : (nom, type H|P, début (phrase, mot|0), ce qu'on voit, [((phrase, mot|0), décalage s, événement)]) — un événement visible toutes les ~2 s ;
# HD-2D ≤ 80 % MESURÉ (un LSO tout en 3D est refusé) ; les 3 premières secondes : checklist virality (PRODUCTION.md « Les skills et leur usage »).
QUEUE = 3.2   # secondes calmes après la dernière phrase (la signature)
HOOK = "0 s : … ; 0,3 s : le premier mot ; 1,2 s : « LA PHRASE CHOC ?! » mot par mot ; 2,5 s : l'événement fort"
PLANS = [
    # ('1', 'H', (1, 0), "Ce qu'on voit", [((1, 0), 0, "événement"), ((1, 0), 1.2, "TEXTE « LA PHRASE CHOC ?! »")]),
]
