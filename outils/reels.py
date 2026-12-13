"""Étape 5 : la feuille des VRAIS extraits (05-rendu/reels.json), lue par outils/incruste.py, qui les pose SOUS le film (vert pur).
    python3 ~/MyStudio/outils/reels.py          (depuis le dossier de l'épisode ou d'un LSOn ; après chaque nouveau découpage ou ecrans.json)
Plein écran et cadres pixel : un rectangle fixe ; écrans des décors 3D (plans « VRAI sur … ») : le rectangle mesuré toutes les 1/3 s par
outils/ecrans.mjs (05-rendu/ecrans.json), la caméra peut bouger. Repères des médias : 01-recherche/MEDIAS.md ; fichiers dans ~/agence-medias/.
Ce qui est propre au sujet vit dans 05-rendu/reels_sujet.py (gabarit : outils/gabarit_reels_sujet.py), exécuté ici avec :
  whole(plan, fichier, début dans la source[, rect, crop, vol])        tout le plan (FULL = l'image entière)
  screen(plan, fichier[, début, crop, t0, t1_])                         suit l'écran vert mesuré du plan (t0/t1_ : un plan qui montre deux vrais)
  L(fichier, t, début dans la source, durée, rect[, crop, vol])         une couche à la main ; PL[plan] = le plan du découpage
vol = 1.0 seulement pour une vraie réaction parlée (RENDU §2 ter : jamais la musique d'un jeu ou d'un film).
"""
import json, os, sys
if any(a in ('-h', '--help') for a in sys.argv[1:]): print(__doc__); sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import episode
_e = episode.trouve(); os.chdir(_e['EP'])
if not os.path.exists('05-rendu/reels_sujet.py'): sys.exit('ERREUR : 05-rendu/reels_sujet.py absent (gabarit : outils/gabarit_reels_sujet.py)')
D = json.load(open('04-decoupage/decoupage.json')); PL = {str(p['plan']): p for p in D['plans']}
EC = json.load(open('05-rendu/ecrans.json')) if os.path.exists('05-rendu/ecrans.json') else {}
WH = (1080, 1920) if _e['LSO'] == '1' else (1920, 1080)
FULL = [0, 0, *WH]
C = []
def L(src, t, src_in, d, rect, crop=None, vol=0.0):
    C.append(dict(src=src, t=round(t, 3), **{'in': round(src_in, 3)}, d=round(d, 3), rect=rect, **({'crop': crop} if crop else {}), vol=vol))
def whole(n, src, src_in, rect=FULL, crop=None, vol=0.0):
    p = PL[n]; L(src, p['debut'], src_in, p['fin'] - p['debut'], rect, crop, vol)
def screen(n, src, src_in=0.0, crop=None, t0=None, t1_=None):   # follow the measured green screen of shot n (only between t0 and t1_ when a shot shows two real things)
    assert n in EC, f'plan {n} : écran vert pas mesuré (node ~/MyStudio/outils/ecrans.mjs {n})'
    p = PL[n]; m = [e for e in EC[n] if (t0 is None or e['t'] >= t0) and (t1_ is None or e['t'] < t1_)]
    assert m, f'plan {n} : aucun écran vert mesuré entre {t0} et {t1_}'
    for i, e in enumerate(m):
        t1 = m[i + 1]['t'] if i + 1 < len(m) else (t1_ or p['fin']); x, y, w, h = e['r']
        ta = (t0 if t0 is not None else p['debut']) if i == 0 and (t0 if t0 is not None else p['debut']) < e['t'] else e['t']   # the first real starts with the shot (its first frame is green otherwise)
        L(src, ta, src_in + (ta - p['debut']), t1 - ta, [x - 1, y - 1, w + 2, h + 2], crop)
exec(compile(open('05-rendu/reels_sujet.py', encoding='utf-8').read(), '05-rendu/reels_sujet.py', 'exec'))
assert C, '05-rendu/reels_sujet.py ne pose aucune couche'
json.dump(dict(medias=f"~/agence-medias/nan_serieux/{_e['SLUG']}", w=WH[0], h=WH[1], couches=C), open('05-rendu/reels.json', 'w'), indent=1)
print(len(C), 'couches')
