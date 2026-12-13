# 06-son/son_sujet.py — la musique et les sons faits en code propres au sujet, lus par outils/son.py (RENDU.md §6).
# Sous la main : band(t0, t1, key, bpm, prog, mel, mel_inst, style='pizz'|'march'|'jazz'|'mallet'|'chug'|'pad'|'tension', lvl), sting(t, key) (carte),
# drop(t) + tic(t) (mise en lumière), wah(), fanfare(), stamp(t), counter_ticks(t0, d), room_tone(t0, t1), F(), H(), note(), hit() ;
# B(plan) début, F_(plan) fin, E(plan, k) temps du k-ième événement, DUR, cards (débuts des cartes de chapitre), CH (accords), THEME, SKIN, LAMENT.
KEY = 62   # ré
# les motifs du sujet : [(temps, demi-tons au-dessus de la tonique, durée en temps)] ; une progression de 4 mesures
MOTIF = [(0, 0, .5), (.5, 3, .5), (1, 7, .75), (2, 8, .5), (2.5, 7, .5), (3, 3, 1)]
PROG = ['i', 'VI', 'iv', 'V']
# la partition : une ligne par passage, calée sur les plans (exemple à remplacer)
band(0, DUR, key=KEY, bpm=96, prog=PROG, mel=MOTIF, mel_inst='bassoon', style='pizz', lvl=.8)
for c in cards: sting(c + .4, KEY)
TGT = {}   # {plan: niveau de la musique en dB} quand un plan le demande (défaut −29,5 : ~11 dB sous la voix)
