# 09-export/extraits_sujet.py — les 6 extraits 9:16 propres au sujet, lus par outils/extraits.py (PRODUCTION.md étape 9, 02-script/script.md §6).
# Sous la main : B(plan, dt) (début du plan + dt), at(début d'un sous-titre) (temps du film où la ligne commence), CUE, CARDS, idx.
# EX : (début, fin) en temps du film : commencer sur un plan ou 0,15 s avant la première phrase, finir 0,1 s avant la phrase suivante ou sur une carte.
EX = {
    # 'E1': (22.4, 127.2, 'x1'),
}
# HOOK : une vraie scène 3D du film qui bouge, son événement fort avant 3 s ; la phrase choc mot par mot dès 1,2 s, en d'autres mots que la voix
# (words : [mot, temps, ligne 0|1]) ; q=False sans « ?! » ; zoom={plan: [z, visée, caméra, expo]} pour cadrer serré sur le sujet.
HOOK = {
    # 'E1': dict(scenes=[['1', B('1'), 0]], words=[['IL', 1.2, 0], ['A', 1.35, 0], ['TOUT', 1.5, 0], ['COMPRIS', 1.7, 1]]),
}
# SCRIPT (facultatif) : le texte affiché de chaque accroche ; sinon les lignes x1… de 02-script/voix-off.md
