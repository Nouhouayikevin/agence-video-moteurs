# 04-decoupage/plans_sujet.py — les pauses et les plans propres au sujet, lus par outils/caler.py (PRODUCTION.md étape 4).
# Repère = n° de phrase (03-voix/phrases/NNN.txt) ou (phrase, 'mot') ; 'mot#2' = la 2e fois ; mot absent = début de la phrase.
# Sous la main : card(titre) (durée d'une carte de chapitre), NUM.update(...) (nombres que whisper écrit en chiffres), at(repère).
NUM.update()   # ex. NUM.update(cent='140')
# PAUSES : (repère, durée s, raison, ouvre) ; ouvre = '' (prolonge le plan d'avant) | 'ouvre' (appartient au plan qui commence là)
#          | 'carte' (la carte de chapitre se pose dans la pause) | 'reel' (un vrai extrait AVEC son son joue dans la pause : REEL)
PAUSES = [
    # (7, card("LE TITRE DU CHAPITRE"), "carte « CHAPITRE 1 · LE TITRE DU CHAPITRE »", 'carte'),
    # (20, .6, "le monde s'assombrit (entrée de la mise en lumière)", 'ouvre'),
]
REEL = {}   # {repère: (n° de plan, 'V', "VRAI plein écran : … (média de MEDIAS.md)")}
SIGNATURE, CALME = 4.0, 10.0   # fin maison : signature « Nan, sérieux ?! », puis écran de fin YouTube calme, sans texte
# P : (n°, style, repère de début, ce qu'on voit, flou, [(repère, événement)]) ; style H = maquette voxel, P = pixel, V = vrai plein écran (vert à l'image) ;
# « VRAI sur … » dans un plan H = le vrai posé DANS le décor (un écran vert du décor). Un événement visible toutes les ~2 s ; HD-2D ≤ 80 %.
P = [
    # (1, 'H', 1, "Ce qu'on voit (le moment de la miniature avant 0:05)", "", [((1, 'mot'), "événement")]),
]
