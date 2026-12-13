# 06-son/bruitages_sujet.py — les vrais bruitages propres au sujet, lus par outils/bruitages.py (skill real-sound, PRODUCTION.md étape 6).
# Chaque son vient de la banque CC0 nan_serieux/sons/ (sons/LICENCES.md) ; s'il manque : Openverse CC0, contrôlé par Earshot, ajouté à la banque.
# Sous la main : B(plan), F(plan), E(plan, k), c(temps, nom, gain dB, pan), bed(nom, fichier, début, fin, [plans], gain dB[, eq]).
S.update({   # nom: (fichier de la banque, début s, fin s, crête dB, eq)
    # 'pin': ('marteau-metal.mp3', 0.0, .25, -23, {'hp': 1500}),
})
# un son sur chaque événement qui en fait un (matière de ce qu'on voit, Earshot describe) ; il s'arrête avec son plan
# c(E('5', 0), 'pin', -2)
amb = []   # les ambiances, seulement sur les plans où leur lieu se voit : amb += bed('oiseaux', 'oiseaux.mp3', 0.0, 30.0, ['6', '14'], -18)
