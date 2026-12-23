#!/bin/bash
# Étape 9, outil commun (FR/EN) : les extraits 9:16, depuis le dossier de l'épisode, après 09-export/extraits.py (feuilles de montage + son).
# Image = le film en portrait (main.js ?v&ext=E…), ses écrans verts remesurés et remplis des vrais extraits de la longue (outils/verts.py, outils/incruste.py ;
# sans 05-rendu/reels.json, pas d'incrustation) ; son = 09-export/E…-son.wav à −14 LUFS (même chaîne en deux passes que outils/mux.sh).
#   bash ~/MyStudio/outils/extraits.sh [E1 E3 …]    RENDER=0 : garde 09-export/X-muet.mp4 ; INCR=0 : garde 09-export/X-vrai.mp4
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
O="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
. "$O/machine.sh"
_E=$(python3 -I "$O/episode.py") || exit 1; eval "$_E"; E=$EP; cd "$E"
[ "$LSO" = 0 ] || { echo "ERREUR : les extraits se font depuis l'épisode, pas un LSO"; exit 1; }
REELS=1; [ -f 05-rendu/reels.json ] || REELS=0
for X in ${*:-E1 E2 E3 E4 E5 E6}; do
  [ -s 09-export/$X-son.wav ] || { echo "ERREUR : 09-export/$X-son.wav absent (09-export/extraits.py d'abord)"; exit 1; }
  [ "${RENDER:-1}" = 0 ] || (cd "$HOME/lemo-opuscar" && LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/video.mjs "$E/05-rendu/film" --q "v=1&ext=$X" --fps 24 --workers ${WORKERS:-2} --size 1080x1920 --out "$E/09-export/$X-muet.mp4")
  [ -s 09-export/$X-muet.mp4 ] || { echo "ERREUR : 09-export/$X-muet.mp4 absent (rendu raté ?)"; exit 1; }
  if [ "$REELS" = 0 ]; then cp 09-export/$X-muet.mp4 09-export/$X-vrai.mp4   # no real clips in this episode
  elif [ "${INCR:-1}" = 1 ]; then ~/lemo-opuscar/.venv/bin/python "$O/verts.py" $X && ~/lemo-opuscar/.venv/bin/python "$O/incruste.py" 09-export/$X-muet.mp4 09-export/$X-reels.json 09-export/$X-vrai.mp4; fi   # INCR=0: keeps 09-export/$X-vrai.mp4
  M=09-export/$X-son.wav
  J=$(ffmpeg -hide_banner -i "$M" -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
  g() { echo "$J" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
  AF="loudnorm=I=-14:TP=-1:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=192000,alimiter=limit=0.79:attack=1:release=60:level=false,aresample=48000"
  ffmpeg -v error -y -i 09-export/$X-vrai.mp4 -i "$M" -map 0:v -map 1:a -c:v copy -af "$AF" -c:a aac -b:a 256k -shortest $CODE_LONG-$X.mp4
  ffmpeg -v error -y -i $CODE_LONG-$X.mp4 -vf scale=720:1280:flags=neighbor $(python3 -I "$O/encodeur.py" rapide) -b:v 900k -maxrate 1200k -bufsize 2400k -c:a aac -b:a 96k 09-export/$CODE_LONG-$X-telephone.mp4
  ffmpeg -hide_banner -i $CODE_LONG-$X.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary | grep -E "I:|Peak:"
  # its own 9:16 thumbnail (PRODUCTION.md step 9, « Les livrables »): the hook frame once the whole shock line is on screen
  (cd "$HOME/lemo-opuscar" && LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/still.mjs "$E/05-rendu/film" 2.2 --q "v=1&ext=$X&nosub=1" --size 1080x1920 --prefix mini_ --out "$E/09-export" >/dev/null </dev/null)
  ffmpeg -v error -y -ss 2.2 -i 09-export/$X-vrai.mp4 -i 09-export/mini_2.2.jpg -filter_complex "[1]chromakey=0x00ff00:0.18:0.04[k];[0][k]overlay=0:0" -frames:v 1 -q:v 2 09-export/$CODE_LONG-$X-miniature.jpg   # the still's green screen filled with the real clip (E4, E6 thumbnails showed raw green, 2026-12-07)
  rm 09-export/mini_2.2.jpg
  cp 09-export/$CODE_LONG-$X.srt 09-export/$CODE_LONG-$X-miniature.jpg .   # next to the mp4: outils/livrer.py puts all three in <CODE>-Extraits/$X/
done
ls -la $CODE_LONG-E*.mp4 09-export/$CODE_LONG-E*-telephone.mp4 09-export/$CODE_LONG-E*-miniature.jpg 09-export/$CODE_LONG-E*.srt
