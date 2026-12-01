# Charge les réglages de LA MACHINE où l'on tourne : ~/agence-video/machines/<hostname>.env
# (Google Colab : /content existe, machines/colab.env). À sourcer : . ~/agence-video/outils/machine.sh
# Une variable déjà définie dans l'environnement gagne toujours (ex. LEMO_ANGLE=egl sh build.sh).
# Sans fichier pour cette machine : avertissement et défauts prudents, rien de propre à un autre PC.
_m="$HOME/agence-video/machines"; _n=$(hostname); [ -d /content ] && _n=colab
if [ -f "$_m/$_n.env" ]; then
  while IFS='=' read -r _k _v; do
    case "$_k" in ''|\#*) continue ;; esac
    _v=${_v%%#*}; _v=$(printf '%s' "$_v" | sed 's/[[:space:]]*$//')
    eval "[ -n \"\${$_k+x}\" ]" || { [ -n "$_v" ] && export "$_k=$_v"; }
  done < "$_m/$_n.env"
else
  echo "machine inconnue ($_n) : copier machines/modele.env en machines/$_n.env et le remplir (ENVIRONNEMENTS.md)" >&2
fi
export LEMO_ANGLE="${LEMO_ANGLE:-vulkan}" WORKERS="${WORKERS:-1}" GARDE_BATTERIE="${GARDE_BATTERIE:-0}"
unset _m _n _k _v
