#!/bin/bash
# Étape 3, commune à toutes les vidéos (longue, LSO, short ; FR ou EN) : la voix d'un coup, puis le tri automatique des phrases à réécouter.
# Studio 2.0 (Kev, 2026-12-08) : plus d'essai partiel ; on génère TOUT, whisper relit tout, Kev n'écoute que les phrases signalées.
#
# Usage, depuis le dossier de la vidéo (l'épisode ou LSOn) :
#   bash ~/MyStudio/outils/voix.sh            gen + contrôle + tri (= tout)
#   bash ~/MyStudio/outils/voix.sh gen [a b | x]     seulement générer (toutes ; a..b ; x = les accroches x1–x6) ; une phrase déjà faite n'est pas refaite
#   bash ~/MyStudio/outils/voix.sh controle [a b | x] whisper sur ces phrases → 03-voix/controle.txt (les autres lignes gardées), puis le tri
#   bash ~/MyStudio/outils/voix.sh refaire 012 087   efface ces phrases et les régénère avec la graine suivante (seeds.txt), puis les recontrôle
# Entrées : 03-voix/phrases/NNN.txt (faites par phrases.py ou outils/phrases_court.py), 03-voix/seeds.txt facultatif (« 007 43 »), 03-voix/locuteurs.txt facultatif (« 002 theo » : profil VOIX_PROFIL_THEO).
# Sortie du tri : 03-voix/A-REECOUTER.txt (numéro, raison, entendu, attendu) ; vide = rien à réécouter.
# Garde intégrée (Kev, 2026-12-08, testée : VoiceStudio fermé → relancé ; 3 phrases lentes → redémarré, phrase suivante faite) : rythme normal VOIX_S_PAR_PHRASE de machines/<hostname>.env ;
#   phrase en échec ou > VOIX_MAX_S → redémarrage + même phrase refaite ; 3 phrases de suite > 2× le normal → redémarrage ; 503 = modèle qui charge : attente ; modèle hors carte → redémarrage ; rythme réel au journal toutes les 20 phrases.
# Réglages : 20 passes de calcul (num_step=20, Kev 2026-12-14 ; 30 du 2026-12-08 au 2026-12-14 : « peu de différence entendue », ~1,5× plus long) ; FR guidance_scale 2.8 (Kev, 2026-11-10) ; EN réglage par défaut du moteur ; profils VOIX_PROFIL_FR/EN de machines/<hostname>.env.
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
O="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
. "$O/machine.sh"
_E=$(python3 -I "$O/episode.py") || exit 1; eval "$_E"
V="$EP/03-voix"; [ -d "$V/phrases" ] || { echo "ERREUR : $V/phrases absent (faire d'abord les phrases)"; exit 1; }
ls "$V"/phrases/*.txt >/dev/null 2>&1 || { echo "ERREUR : aucune phrase .txt dans $V/phrases"; exit 1; }
cd "$V"
if [ "$LANGUE" = fr ]; then LANG_NOM=French; PROFIL=${VOIX_PROFIL_FR:?profil FR absent de machines/$(hostname).env}; EXTRA=(-F guidance_scale=2.8 -F num_step=20)
else LANG_NOM=English; PROFIL=${VOIX_PROFIL_EN:?profil EN absent de machines/$(hostname).env}; EXTRA=(-F num_step=20); fi
if [ -s voix-reglage.json ]; then   # a channel with its own [voix] (voix_groupes.py) : its effect, 24-bit files
  PV=$(python3 -I -c "import json; print(json.load(open('voix-reglage.json')).get('profil', ''))") || exit 1
  if [ -n "$PV" ]; then [[ $PV =~ ^VOIX_PROFIL_[A-Z0-9_]+$ ]] || { echo "ERREUR : profil invalide dans voix-reglage.json"; exit 1; }; PROFIL=${!PV:-};   # name checked before the indirect expansion
    [ -n "$PROFIL" ] || { echo "ERREUR : $PV absent de machines/$(hostname).env (recréer la voix : voix/VOIX.md)"; exit 1; }; fi
  EFFET=$(python3 -I -c "import json; print(json.load(open('voix-reglage.json'))['effet'])") || exit 1; EXTRA+=(-F effect_preset="$EFFET" -F wav_bits=24); fi
URL=${VOIX_URL:-http://127.0.0.1:3900}
NORM=${VOIX_S_PAR_PHRASE:-26}; MAXS=${VOIX_MAX_S:-150}; LENT=$((NORM * 2))   # the normal rate of this PC (machines/<hostname>.env) ; the guard below

# —— the guard (Kev, 2026-12-08: « il faut que ça marche vraiment ») : VoiceStudio slows down over time (L008 : 26 s → 524 s per sentence).
# A sentence over MAXS s or failed → VoiceStudio restarted, the same sentence tried again ; 3 sentences in a row over 2× the normal rate → restarted
# before the next one ; the model must sit on the graphics card (>= 3 GB used once it has spoken). Every 20 sentences: the real rate in the log.
vs_restart() {   # $1 = why. Only where VoiceStudio is a Windows program on this PC (VOIX_EXE) ; elsewhere: say it, stop
  echo "$(date +%H:%M:%S) GARDE : $1 → VoiceStudio redémarré"
  [ -n "${VOIX_EXE:-}" ] && command -v taskkill.exe >/dev/null || { echo "ERREUR : redémarrage impossible ici (VOIX_EXE absent) : relancer VoiceStudio à la main"; exit 1; }
  taskkill.exe /IM VoiceStudio.exe /F >/dev/null 2>&1 || true; sleep 4
  (cd /mnt/c && timeout 30 powershell.exe -NoProfile -Command "Start-Process -FilePath '$VOIX_EXE'" </dev/null >/dev/null 2>&1) || true   # cmd.exe « start » never gave the hand back (2026-12-08)
  local i; for i in $(seq 1 60); do curl -s -m 3 -o /dev/null "$URL" && { sleep 5; return 0; }; sleep 3; done
  echo "ERREUR : VoiceStudio ne revient pas après le redémarrage"; exit 1; }
vite() {   # Windows starves VoiceStudio in the background (2026-12-23 : 59 s for 9 words, card at 5 % ; 6 s after this) : priority up, once the model is loaded. Never blocks the voice
  command -v powershell.exe >/dev/null || return 0
  (cd /mnt/c && timeout 30 powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w "$O/voix_vite.ps1")" </dev/null 2>/dev/null | tr -d '\r') || true; }
gpu_ok() {   # the voice model is on the graphics card (WSL sees the card's memory) ; no nvidia-smi = nothing to check
  local s=/usr/lib/wsl/lib/nvidia-smi m; [ -x "$s" ] || return 0
  m=$("$s" --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | head -1); [ "${m:-0}" -ge 3000 ]; }

garde() {   # A=tout : toutes ; A=x : les accroches ; sinon les numéros A..B
  [ "$A" = tout ] && return 0
  case "$1" in x*) [ "$A" = x ] ;; *) [ "$A" = x ] && return 1; local k=$((10#$1)); [ "$k" -ge "$A" ] && [ "$k" -le "$B" ] ;; esac; }

gen() {
  A=${1:-tout}; B=${2:-$A}
  curl -s -m 5 -o /dev/null "$URL" || vs_restart "VoiceStudio ne répond pas sur $URL"   # closed or crashed: started again (fermer les jeux : ~5 Go de carte)
  local n out seed fait=0 tot=0 nb=0 lents=0
  ( for _ in 1 2 3 4 5 6; do sleep 15; vite; done ) >/dev/null 2>&1 &   # the model loads on the first sentence (~1 min) : raised as soon as it is there, not after it
  local AVITE=$!
  for f in phrases/*.txt; do
    n=$(basename "$f" .txt); garde "$n" || continue
    out="phrases/$n.wav"; [ -s "$out" ] && continue
    seed=$(awk -v n="$n" '$1 == n {print $2}' seeds.txt 2>/dev/null || true); seed=${seed:-42}   # no seeds.txt on a new episode: graine 42 (2026-12-08 : set -e killed the run silently here)
    local P=$PROFIL; grep -q "^$n theo" locuteurs.txt 2>/dev/null && P=${VOIX_PROFIL_THEO:?profil de Théo absent de machines/$(hostname).env}   # série « Attends, quoi ? » : les répliques de Théo (phrases_court.py)
    echo "$(date +%H:%M) $CODE $n (graine $seed$( [ "$P" = "$PROFIL" ] || echo ", Théo"))"
    local code essai t0 dt
    for essai in 1 2; do
      t0=$(date +%s)
      code=$(curl -s -m "$MAXS" -X POST "$URL/generate" -F "text=<$f" -F language=$LANG_NOM -F engine=voxcpm2 \
        --form-string "profile_id=$P" -F seed=$seed "${EXTRA[@]}" -o "$out.part" -w "%{http_code}") || code=000
      dt=$(( $(date +%s) - t0 ))
      local w=0; while [ "$code" = 503 ] && [ "$w" -lt 30 ]; do   # 503 = busy, the model still loading (just after a start): wait, never restart for it (≤ 5 min)
        sleep 10; w=$((w + 1)); t0=$(date +%s)
        code=$(curl -s -m "$MAXS" -X POST "$URL/generate" -F "text=<$f" -F language=$LANG_NOM -F engine=voxcpm2 \
          --form-string "profile_id=$P" -F seed=$seed "${EXTRA[@]}" -o "$out.part" -w "%{http_code}") || code=000
        dt=$(( $(date +%s) - t0 )); done
      if [ "$code" = 200 ] && file "$out.part" | grep -q WAVE; then mv "$out.part" "$out"; fait=$((fait + 1)); break; fi
      rm -f "$out.part"
      [ "$essai" = 1 ] && vs_restart "phrase $n en échec ou au-delà de $MAXS s (http $code, $dt s)" || echo "ERREUR $n (http $code) : phrase sautée, relancer « voix.sh gen » la refera"
    done
    if [ -s "$out" ]; then
      tot=$((tot + dt)); nb=$((nb + 1))
      { [ "$nb" = 1 ] || [ "$dt" -gt "$LENT" ]; } && vite
      [ "$nb" = 1 ] && ! gpu_ok && vs_restart "le modèle n'est pas sur la carte graphique (moins de 3 Go utilisés)"
      if [ "$dt" -gt "$LENT" ]; then lents=$((lents + 1)); else lents=0; fi
      [ "$lents" -ge 3 ] && { vs_restart "3 phrases de suite au-delà de $LENT s (normal : $NORM s)"; lents=0; }
      [ $((nb % 20)) = 0 ] && echo "$(date +%H:%M) rythme : $((tot / nb)) s par phrase en moyenne (normal sur ce PC : $NORM s)"
    fi
  done
  kill "$AVITE" 2>/dev/null || true
  echo "$(date +%H:%M) $CODE : $fait phrase(s) générée(s)$( [ "$nb" -gt 0 ] && echo " ; $((tot / nb)) s par phrase (normal : $NORM s)")"
}

controle() {
  A=${1:-tout}; B=${2:-$A}; local W=${WHISPER:-$HOME/whisper.cpp} T; T=$(mktemp -d); trap 'rm -rf "${T:-}"; trap - RETURN' RETURN   # once: a RETURN trap left set fires on every later function return (T unbound under set -u)
  [ -x "$W/build/bin/whisper-cli" ] || { echo "ERREUR : whisper.cpp absent ($W/build/bin/whisper-cli)"; exit 1; }
  touch controle.txt; : > "$T/new"
  for f in phrases/*.wav; do
    n=$(basename "$f" .wav); garde "$n" || continue
    ffmpeg -nostdin -loglevel error -y -i "$f" -ar 16000 -ac 1 "$T/a.wav"
    out=$("$W/build/bin/whisper-cli" -m "$W/models/ggml-large-v3-turbo-q5_0.bin" -t "$(nproc)" -l auto -nt -f "$T/a.wav" 2>"$T/err" | tr '\n' ' ')
    lang=$(grep -o "auto-detected language: [a-z]* (p = [0-9.]*)" "$T/err" | sed 's/auto-detected language: //' || true)
    echo "$n | ${lang:-?} | $out | $(tr '\n' ' ' < phrases/$n.txt)" | tee -a "$T/new" | cut -c1-160
  done
  # les lignes refaites remplacent les anciennes, les autres restent (un « refaire » ne perd pas le contrôle du reste)
  { awk -F' [|] ' 'NR == FNR {nv[$1] = 1; next} !($1 in nv)' "$T/new" controle.txt; cat "$T/new"; } | sort > "$T/tout" && mv "$T/tout" controle.txt
  tri
}

tri() {   # la liste pour Kev : mauvaise langue, langue < 95 %, ou texte entendu trop loin du texte envoyé (whisper écrit les nombres en chiffres : on compare sans eux)
  python3 -I - "$LANGUE" <<'PY'
import difflib, re, sys, unicodedata
L = sys.argv[1]; out = []
norm = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', re.sub(r'\[[^]]*\]', '', s.lower())).encode('ascii', 'ignore').decode())
for line in open('controle.txt'):
    p = [x.strip() for x in line.split(' | ', 3)]
    if len(p) < 4: continue
    n, lang, heard, sent = p; m = re.match(r'([a-z]+) \(p = ([0-9.]+)\)', lang); why = []
    if not m or m.group(1) != L: why.append(f'langue {lang}')
    elif float(m.group(2)) < .95: why.append(f'langue {L} à {float(m.group(2)):.0%}')
    r = difflib.SequenceMatcher(None, norm(heard), norm(sent)).ratio()
    if r < .8 and not re.search(r'\d', heard): why.append(f'texte proche à {r:.0%}')
    if why: out.append(f"{n} | {', '.join(why)} | entendu : {heard} | envoyé : {sent}")
open('A-REECOUTER.txt', 'w').write('\n'.join(out) + ('\n' if out else ''))
print(f'{len(out)} phrase(s) à réécouter → 03-voix/A-REECOUTER.txt' if out else 'aucune phrase à réécouter')
PY
}

refaire() {
  [ $# -gt 0 ] || { echo "ERREUR : donner les numéros (voix.sh refaire 012 087)"; exit 1; }
  for n in "$@"; do
    [ -f "phrases/$n.txt" ] || { echo "ERREUR : phrases/$n.txt absent"; exit 1; }
    s=$(awk -v n="$n" '$1 == n {print $2}' seeds.txt 2>/dev/null || true); s=$(( ${s:-42} + 1 ))
    { grep -v "^$n " seeds.txt 2>/dev/null || true; echo "$n $s"; } > seeds.tmp && mv seeds.tmp seeds.txt
    rm -f "phrases/$n.wav"; echo "$n → graine $s"
  done
  for n in "$@"; do case $n in x*) gen x ;; *) gen $((10#$n)) $((10#$n)) ;; esac; done
  for n in "$@"; do case $n in x*) controle x ;; *) controle $((10#$n)) $((10#$n)) ;; esac; done
}

case "${1:-tout}" in
  gen) shift; gen "$@" ;;
  controle) shift; controle "$@" ;;
  refaire) shift; refaire "$@" ;;
  tri) tri ;;
  tout) gen; controle ;;
  *) echo "ERREUR : commande inconnue « $1 » (--help)"; exit 1 ;;
esac
