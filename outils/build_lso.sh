#!/bin/bash
# Étape 5, outil commun : l'image d'un LSO (9:16, 1080×1920, muette), FR ou EN, depuis le dossier LSOn.
#   bash ~/MyStudio/outils/build_lso.sh [prepa|planche]     prepa : film prêt sans rendu ; planche : seulement la planche de revue
# Même moteur que la longue (05-rendu/film ; EN : le FR), copié ici par lso_film.py ; tous les plans 3D sauf type P ; main.js dessine textes et sous-titres.
# Sorties : LSOn/05-rendu/LSOn-rendu-muet.mp4, LSOn/05-rendu/LSOn-planche.jpg.
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
O="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
. "$O/machine.sh"
_E=$(python3 -I "$O/episode.py") || exit 1; eval "$_E"
[ "$LSO" = 1 ] || { echo "ERREUR : $EP n'est pas un LSO (longue : build_long.sh)"; exit 1; }
R="$EP/05-rendu"; N=$CODE; LIB=${LIB:-$HOME/lemo-opuscar}
[ -f "$EP/04-decoupage/hook.json" ] || { echo "ERREUR : 04-decoupage/hook.json absent (la phrase choc des 3 premières secondes)"; exit 1; }
(cd "$EP" && python3 -I "$O/lso_decoupage.py" >/dev/null && python3 -I "$O/lso_film.py" >/dev/null)
for f in "$R"/film/*.js; do T=$(mktemp --suffix=.mjs); cp "$f" "$T"; node --check "$T" || { echo "ERREUR DE SYNTAXE dans $f"; rm "$T"; exit 1; }; rm "$T"; done
python3 -I "$HOME/MyStudio/nan_serieux/style-pixel/code/commentaires.py" "$R"/film/*.js
if grep -lq "hd/ciel.js" "$R"/film/*.js 2>/dev/null; then bash "$O/shaders.sh" "$R/film"; fi   # ciel physique (RENDU.md §3 quater) : ses bibliothèques, hors Git, posées avant le rendu
cp "$EP/04-decoupage/decoupage.json" "$R/film/"
python3 -I - "$R" "$N" <<'PY'
import json, sys
R, N = sys.argv[1:]; D = json.load(open(f'{R}/film/decoupage.json')); S = json.load(open(f'{R}/film/subs.json'))['cues']; P = D['plans']
H = json.load(open(f'{R}/../04-decoupage/hook.json'))   # the shock line of the first 3 s (script « Les 3 premières secondes »)
d = P[1]['debut']; hook = dict(d=d, text=' '.join(c['text'] for c in S if c['t0'] < d - .1), scenes=[[P[0]['plan'], 0, 0]], words=H['words'])
json.dump({N: dict(dur=D['duree_finale'], hook=hook, end=dict(d=0, text=''), segs=[[d, D['duree_finale']]])}, open(f'{R}/film/ext.json', 'w'), ensure_ascii=False, indent=1)
PY
[ "${1:-}" = prepa ] && { echo "$N prêt, pas de rendu"; exit 0; }
cd "$LIB"
DUR=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['duree_finale'])" "$R/film/decoupage.json")
rm -rf "$R/stills"; mkdir -p "$R/stills"
LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/still.mjs "$R/film" --range 0.3:$DUR:1.2 --q "v=1&ext=$N" --size 1080x1920 --out "$R/stills" </dev/null >/dev/null
(cd "$R/stills" && ls t_*.jpg | sort -t_ -k2 -g | sed "s|^|$R/stills/|") | xargs .venv/bin/python core/render/sheet.py "$R/$N-planche.jpg" --cols 10 --w 160
[ "${1:-}" = planche ] && exit 0
LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/video.mjs "$R/film" --q "v=1&ext=$N" --fps 24 --workers ${WORKERS:-1} --size 1080x1920 --out "$R/$N-rendu-muet.mp4"
NB=$(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=nb_read_packets -of csv=p=0 "$R/$N-rendu-muet.mp4" | tr -dc 0-9)   # this ffprobe prints « 1923, »
python3 -c "import sys; n, d = int(sys.argv[1]), float(sys.argv[2]); assert abs(n - round(d * 24)) <= 1, f'rendu : {n} images pour {d} s'" "$NB" "$DUR"
