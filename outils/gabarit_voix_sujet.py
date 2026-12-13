# 03-voix/voix_sujet.py — la voix propre au sujet, lue par outils/phrases.py (données seulement ; nan_serieux/voix/VOIX.md).
# PONCT : ponctuation dite (FR) — (morceau exact du texte d'affichage, même morceau avec ses pauses) ; une ou deux pauses par phrase au plus, aucun mot changé.
PONCT = [
    # ("Le premier gagne vingt crédits", "Le premier gagne… vingt crédits"),
]
# SAY : noms et sigles écrits pour l'oreille (une seule passe, le plus long d'abord). FR : « GTA » → « G T A » ; EN : sigles avec des points (« G.T.A. »).
SAY = {
    # 'PNJ': 'P N J',
}
# JEU : début de phrase → tag (une phrase sur cinq au plus ; [laughing] avant une pique, [sigh] avant un moment grave, [Surprise-wa] ; jamais de chuchotement,
# jamais de consigne anglaise entre parenthèses sur une phrase française).
JEU = {
    # 'Attends, quoi ?': '[Surprise-wa] ',
}
JEU_LSO = {1: {}, 2: {}, 3: {}, 4: {}}   # le même jeu pour chaque LSO
