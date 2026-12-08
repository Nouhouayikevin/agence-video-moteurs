#!/bin/bash
# Étape 9, outil commun (longue FR/EN) : vidéo 16:9 finale, sous-titres .srt et 2 ou 3 miniatures (?thumb=1, 2, 3 du film), copiés à la racine de l'épisode.
#   bash ~/MyStudio/outils/export_long.sh     (depuis le dossier de l'épisode, après build_long.sh et mux.sh)
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,3p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
O="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
. "$O/machine.sh"
_E=$(python3 -I "$O/episode.py") || exit 1; eval "$_E"; cd "$EP"
[ "$LSO" = 0 ] || { echo "ERREUR : $CODE est un LSO"; exit 1; }
[ -s 06-son/$CODE-v1.mp4 ] || { echo "ERREUR : 06-son/$CODE-v1.mp4 absent (mux.sh d'abord)"; exit 1; }
python3 -I - "$SLUG" <<'PY'
import json, sys
D = json.load(open('04-decoupage/decoupage.json')); C = json.load(open('05-rendu/film/subs.json'))['cues']
fin = lambda t: t + sum(p['duree'] for p in D['pauses'] if p['a_voix'] <= t + 1e-6)   # same mapping as main.js (voice time → film time)
ts = lambda s: '%02d:%02d:%02d,%03d' % (s // 3600, s % 3600 // 60, s % 60, round(s % 1 * 1000) % 1000)
out = []
for i, c in enumerate(C):
    t0 = fin(c['t0']) - .05; t1 = fin(C[i + 1]['t0']) - .05 if i + 1 < len(C) else D['duree_finale'] - D['queue'] + 2.5
    assert t1 > t0, f'sous-titre {i + 1} : fin {t1:.2f} avant début {t0:.2f}'
    out.append(f"{i + 1}\n{ts(t0)} --> {ts(t1)}\n{c['text']}\n")
open(f'09-export/{sys.argv[1]}.srt', 'w').write('\n'.join(out))
print(len(C), 'sous-titres')
PY
# 2 or 3 thumbnails for YouTube's « Test et comparaison » (Kev, 2026-12-08): main.js draws variant n for ?thumb=n (1 = the favourite)
rm -f 09-export/miniature_*.jpg 09-export/$CODE-miniature*.jpg $CODE-miniature*.jpg
M=()
for n in 1 2 3; do
  (cd "$HOME/lemo-opuscar" && LEMO_ANGLE=${LEMO_ANGLE:-vulkan} node core/render/still.mjs "$EP/05-rendu/film" 0 --q thumb=$n --size 1920x1080 --prefix miniature_ --out "$EP/09-export" >/dev/null)
  f=09-export/$CODE-miniature$([ $n = 1 ] || echo -$n).jpg; mv 09-export/miniature_*.jpg "$f"
  for g in "${M[@]}"; do cmp -s "$f" "$g" && { rm "$f"; f=; break; }; done   # same image as an earlier one: main.js has no variant n
  [ -n "$f" ] && M+=("$f")
done
[ ${#M[@]} -ge 2 ] || echo "ATTENTION : une seule miniature ; longue et film en demandent 2 ou 3 (thumb=2, thumb=3 dans main.js, PRODUCTION.md étape 9)"
cp 06-son/$CODE-v1.mp4 $SLUG.mp4
cp 09-export/$SLUG.srt "${M[@]}" .
ls -la $SLUG.mp4 $SLUG.srt $CODE-miniature*.jpg
