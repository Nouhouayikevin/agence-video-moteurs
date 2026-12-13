// LSOn/05-rendu/textes.js — les textes et les plans pixel d'un LSO (outils/lso_film.py les met dans main.js, depuis outils/lso_main.js).
// SIG = l'événement de la signature maison. K(plan, k, id, texte, {col, sc}) mot-clé · Lb(plan, k, id, nom) étiquette · St(plan, k, id, tampon, x, y)
// · ov(début, durée, slot, dessin). Un mot-clé par phrase, au-dessus des sous-titres (RENDU.md §4) ; chaque glyphe dans font.js.
const SIG = ['1', 0];
// K('1', 1, 'choc', LANG_EN ? 'THE SHOCK LINE' : 'LA PHRASE CHOC', { col: C.cor, sc: 3 });
// les plans pixel (type P) : S['3'] = (lt, t) => { … } — aussi riches qu'un plan 3D (loi du détail), au moins 20 % du temps
