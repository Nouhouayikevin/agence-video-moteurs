#!/bin/bash
# Étape 3, outil commun : le garde de VoiceStudio pendant une longue génération de voix (Kev, 2026-12-08).
#   bash ~/MyStudio/outils/voix_garde.sh [secondes]      (150 par défaut ; à lancer en tâche de fond suivie, à côté de la chaîne voix)
# VoiceStudio s'encrasse avec le temps (L008 : 30-45 s par phrase, puis 90, 150, 275, 524 s ; un redémarrage rend 45 s).
# Toutes les 10 s : si une requête de voix (curl …/generate) tourne depuis plus de [secondes], il ferme VoiceStudio et le relance.
# La phrase en cours est alors sautée (« ERREUR … http 000 ») : « voix.sh gen » la refait à la fin. Une ligne par redémarrage.
set -uo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
LIM=${1:-150}; EXE='C:\Program Files\VoiceStudio\VoiceStudio.exe'
while true; do
  age=$(ps -eo etimes,args | awk '/[c]url .*127\.0\.0\.1:3900\/generate/ {print $1; exit}')
  if [ -n "$age" ] && [ "$age" -gt "$LIM" ]; then
    echo "$(date +%H:%M:%S) phrase à ${age} s > ${LIM} s : VoiceStudio redémarré"
    taskkill.exe /IM VoiceStudio.exe /F >/dev/null 2>&1
    sleep 4; (cd /mnt/c && cmd.exe /c start "" "$EXE" >/dev/null 2>&1)
    for i in $(seq 1 40); do [ "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:3900/)" = 200 ] && break; sleep 3; done
    sleep 30
  fi
  sleep 10
done
