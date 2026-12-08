#!/bin/bash
# Ciel physique (choix de Kev, 2026-12-08) : pose dans un film les bibliothèques de style-hd2d/code/hd/ciel.js (nuages en volume, ciel, lumière : Takram, MIT ; ombre dans les coins : N8AO, CC0).
#   bash ~/MyStudio/outils/shaders.sh <dossier du film>   construit si besoin, puis copie hd/libs.js et hd/ciel-assets/ dans le film et complète sa table d'imports (index.html)
#   bash ~/MyStudio/outils/shaders.sh maj                 met les bibliothèques à jour (npm update), reconstruit, dit les versions (à chaque séance : INSTALLATION §6 bis)
# Rien de tout ça n'entre dans Git : tout se refait par cet outil (style-hd2d/shaders/package.json garde les versions).
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] || [ -z "${1:-}" ] && { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; [ -n "${1:-}" ]; exit $?; }
D="$(cd "$(dirname "$(readlink -f "$0")")/../style-hd2d/shaders" && pwd)"; B="$D/build"
URL_STBN="https://media.githubusercontent.com/media/takram-design-engineering/three-geospatial/9627216cc50057994c98a2118f3c4a23765d43b9/packages/core/assets/stbn.bin"
construit() {
  cd "$D"
  [ -d node_modules/@takram/three-clouds ] || npm install --legacy-peer-deps --no-audit --no-fund --fetch-retries=5 --fetch-timeout=120000 >/dev/null
  mkdir -p "$B/ciel-assets"
  npx esbuild libs-entry.js --bundle --format=esm --external:three --external:'three/*' --outfile="$B/libs.js" --log-level=warning
  cp node_modules/@takram/three-clouds/assets/{local_weather.png,turbulence.png,shape.bin,shape_detail.bin} "$B/ciel-assets/"
  local s; s=$(stat -c %s "$B/ciel-assets/stbn.bin" 2>/dev/null || echo 0)
  for i in 1 2 3; do [ "$s" = 1048576 ] && break; curl -sL --retry 3 -m 400 -o "$B/ciel-assets/stbn.bin" "$URL_STBN" || true; s=$(stat -c %s "$B/ciel-assets/stbn.bin" 2>/dev/null || echo 0); done
  [ "$s" = 1048576 ] || { echo "ERREUR : stbn.bin incomplet ($s octets sur 1048576) : réseau ? relancer"; exit 1; }
}
if [ "$1" = maj ]; then
  cd "$D" && npm update --legacy-peer-deps --no-audit --no-fund >/dev/null && rm -f "$B/libs.js" && construit
  cd "$D" && npm ls --depth=0 2>/dev/null | tail -n +2; echo "bibliothèques à jour, $B/libs.js reconstruit (recopier dans les films en cours : shaders.sh <film>)"; exit 0
fi
F="$(cd "$1" 2>/dev/null && pwd)" || { echo "ERREUR : dossier du film « $1 » absent"; exit 1; }
[ -f "$F/index.html" ] || { echo "ERREUR : $F/index.html absent (ce n'est pas un dossier de film)"; exit 1; }
[ -s "$B/libs.js" ] && [ "$(stat -c %s "$B/ciel-assets/stbn.bin" 2>/dev/null || echo 0)" = 1048576 ] || construit
mkdir -p "$F/hd/ciel-assets" && cp "$B/libs.js" "$F/hd/libs.js" && cp "$B"/ciel-assets/* "$F/hd/ciel-assets/"
grep -q '"three/examples/jsm/"' "$F/index.html" || sed -i 's|"three/addons/":"/node_modules/three/examples/jsm/"|&,"three/examples/jsm/":"/node_modules/three/examples/jsm/"|' "$F/index.html"
grep -q '"three/examples/jsm/"' "$F/index.html" || { echo "ERREUR : table d'imports de $F/index.html non reconnue : ajouter \"three/examples/jsm/\":\"/node_modules/three/examples/jsm/\""; exit 1; }
echo "ciel physique posé dans $F (hd/libs.js, hd/ciel-assets/)"
