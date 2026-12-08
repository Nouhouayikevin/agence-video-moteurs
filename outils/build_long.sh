#!/bin/bash
# Étape 5, outil commun : l'image de la longue (16:9, 1920×1080, muette), FR ou EN, depuis le dossier de l'épisode.
#   bash ~/MyStudio/outils/build_long.sh            vérifie le code, sous-titres, temps de lecture, rendu, planche
#   bash ~/MyStudio/outils/build_long.sh prepa      tout sauf le rendu (pour vérifier vite)
#   bash ~/MyStudio/outils/build_long.sh planche    seulement les images fixes et la planche (revue avant le rendu complet)
# EN : le film EN EST le dossier film FR (main.js / hd2d.js lisent la langue dans le chemin « /en/ ») : synchronisé d'abord, seuls decoupage.json, subs.json et ext.json (extraits) sont EN.
# Sorties : 05-rendu/<CODE>-rendu-muet.mp4, 05-rendu/<CODE>-planche.jpg.
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
O="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
. "$O/machine.sh"
_E=$(python3 -I "$O/episode.py") || exit 1; eval "$_E"
[ "$LSO" = 0 ] || { echo "ERREUR : $CODE est un LSO : bash $O/build_lso.sh"; exit 1; }
R="$EP/05-rendu"; LIB=${LIB:-$HOME/lemo-opuscar}
[ -f "$EP/04-decoupage/decoupage.json" ] || { echo "ERREUR : 04-decoupage/decoupage.json absent (étape 4 d'abord)"; exit 1; }
if [ "$LANGUE" = en ]; then
  [ -d "$FR/05-rendu/film" ] || { echo "ERREUR : film FR absent ($FR/05-rendu/film)"; exit 1; }
  mkdir -p "$R/film" && rsync -a --delete --exclude decoupage.json --exclude subs.json --exclude ext.json "$FR/05-rendu/film/" "$R/film/"
fi
for f in "$R"/film/*.js; do   # a « // » in the middle of a line has broken the film several times: syntax, then code swallowed by a comment
  node --check "$f" 2>/dev/null || node --input-type=module -e "import fs from 'fs'; new Function(fs.readFileSync(process.argv[1],'utf8').replace(/^import.*$/mg,'').replace(/^export /mg,'').replace(/await /g,''))" "$f" || { echo "ERREUR DE SYNTAXE dans $f"; exit 1; }
done
python3 -I "$HOME/MyStudio/nan_serieux/style-pixel/code/commentaires.py" "$R"/film/*.js
if grep -lq "hd/ciel.js" "$R"/film/*.js 2>/dev/null; then bash "$O/shaders.sh" "$R/film"; fi   # ciel physique (RENDU.md §3 quater) : ses bibliothèques, hors Git, posées avant le rendu
cp "$EP/04-decoupage/decoupage.json" "$R/film/"
(cd "$EP" && python3 -I "$O/subs.py" >/dev/null)
DUR=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['duree_finale'])" "$R/film/decoupage.json")
cd "$LIB"
LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/readcheck.mjs "$R/film" --size 1920x1080 || true   # reading times of the screen texts
[ "${1:-}" = prepa ] && { echo "$CODE prêt ($DUR s), pas de rendu"; exit 0; }
if [ "${1:-}" != planche ]; then
  LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/video.mjs "$R/film" --fps 24 --workers ${WORKERS:-2} --size 1920x1080 --out "$R/$CODE-rendu-muet.mp4"
  N=$(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=nb_read_packets -of csv=p=0 "$R/$CODE-rendu-muet.mp4" | tr -dc 0-9)   # this ffprobe prints « 1923, »
  python3 -c "import sys; n, d = int(sys.argv[1]), float(sys.argv[2]); assert abs(n - round(d * 24)) <= 1, f'rendu : {n} images pour {d} s (attendu {round(d * 24)})'" "$N" "$DUR"
fi
rm -rf "$R/stills"; mkdir -p "$R/stills"
LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/still.mjs "$R/film" --range 0.5:$DUR:1.5 --size 1920x1080 --out "$R/stills"
(cd "$R/stills" && ls t_*.jpg | sort -t_ -k2 -g | sed "s|^|$R/stills/|") | xargs .venv/bin/python core/render/sheet.py "$R/$CODE-planche.jpg" --cols 8 --w 240
echo "$CODE : $R/$CODE-planche.jpg"
