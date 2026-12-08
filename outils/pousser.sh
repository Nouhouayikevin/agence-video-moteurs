#!/bin/bash
# Pousse le studio sur GitHub ET vérifie que GitHub a reçu (Studio 2.0, 2026-12-08) : moteurs/ d'abord, puis le studio.
#   bash ~/MyStudio/outils/pousser.sh
# Refuse (code 1) si un dépôt n'a pas de branche suivie, si le push échoue, ou si GitHub n'a pas le même commit que le PC.
# Leçon : après le nettoyage de l'historique (git filter-repo), la branche n'avait plus de suivi ; « git push -q | tail -1 » cachait l'erreur et 13 commits sont restés sur le PC seulement.
set -uo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
S="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"; ko=0
for d in "$S/moteurs" "$S"; do
  cd "$d" || { echo "ERREUR : $d absent"; exit 1; }
  b=$(git rev-parse --abbrev-ref HEAD)
  git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1 || { echo "$(basename "$d") : pas de suivi, je le pose (origin/$b)"; git push -u origin "$b" >/dev/null 2>&1; }
  out=$(git push 2>&1) || { echo "ERREUR push $(basename "$d") : $(echo "$out" | tail -2)"; ko=1; continue; }
  l=$(git rev-parse HEAD); r=$(git ls-remote origin "refs/heads/$b" | cut -f1)
  if [ "$l" = "$r" ]; then echo "$(basename "$d") : GitHub à jour (${l:0:8})"; else echo "ERREUR $(basename "$d") : PC ${l:0:8}, GitHub ${r:0:8}"; ko=1; fi
  [ -z "$(git status --porcelain --untracked-files=no)" ] || echo "  ($(basename "$d") : fichiers modifiés non commités : $(git status --porcelain --untracked-files=no | wc -l))"
done
exit $ko
