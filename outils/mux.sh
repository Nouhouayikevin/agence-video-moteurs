#!/bin/bash
# Étape 6, outil commun (longue FR/EN) : image + mix → 06-son/<CODE>-v1.mp4 à −14 LUFS (loudnorm en deux passes, crête vraie ≤ −1 dBTP), + copie téléphone < 30 Mo.
# Image : 05-rendu/<CODE>-rendu-vrai.mp4 (vrais extraits incrustés, outils/incruste.py) s'il existe, sinon 05-rendu/<CODE>-rendu-muet.mp4.
# Dernier étage : limiteur à 4× la fréquence pour que la crête vraie reste sous −1 dBTP.
#   bash ~/MyStudio/outils/mux.sh        (depuis le dossier de l'épisode, après 06-son/son.py)
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
O="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
_E=$(python3 -I "$O/episode.py") || exit 1; eval "$_E"; cd "$EP"
M=06-son/$CODE-mix.wav; I=05-rendu/$CODE-rendu-vrai.mp4; [ -f "$I" ] || I=05-rendu/$CODE-rendu-muet.mp4
for f in "$M" "$I"; do [ -s "$f" ] || { echo "ERREUR : $f absent"; exit 1; }; done
dv=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$I"); da=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$M")
python3 -c "import sys; v, a = map(float, sys.argv[1:]); assert abs(v - a) < .1, f'image {v:.2f} s, son {a:.2f} s : ils doivent avoir la même durée'" "$dv" "$da"
J=$(ffmpeg -hide_banner -i "$M" -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
g() { echo "$J" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
AF="loudnorm=I=-14:TP=-1:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=192000,alimiter=limit=0.79:attack=1:release=60:level=false,aresample=48000"
ffmpeg -v error -y -i "$I" -i "$M" -map 0:v -map 1:a -c:v copy -af "$AF" -c:a aac -b:a 256k -shortest 06-son/$CODE-v1.mp4
T=1280:720; R="-b:v 300k -maxrate 420k -bufsize 840k"; [ "$(ffprobe -v error -select_streams v -show_entries stream=height -of csv=p=0 "$I")" = 1920 ] && { T=720:1280; R="-b:v 1300k -maxrate 1800k -bufsize 3600k"; }   # un short est vertical et court
ffmpeg -v error -y -hwaccel auto -threads 2 -i 06-son/$CODE-v1.mp4 -vf scale=$T:flags=$([ $T = 720:1280 ] && echo area || echo neighbor) $(python3 -I "$O/encodeur.py" rapide) $R \
  -c:a aac -b:a 96k 06-son/$CODE-v1-telephone.mp4
ffmpeg -hide_banner -i 06-son/$CODE-v1.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary | grep -E "I:|Peak:"
ls -la 06-son/$CODE-v1.mp4 06-son/$CODE-v1-telephone.mp4
