#!/bin/bash
# Installe le kit CUDA de NVIDIA sous WSL (méthode officielle NVIDIA « wsl-ubuntu », 2026-12-08), pour compiler whisper.cpp sur la carte.
#   sudo bash ~/MyStudio/outils/installer_cuda.sh [version]      (défaut : 13-3 ; il faut ≥ 12.8 pour une carte RTX 50xx)
# Jamais de pilote installé dans WSL : le pilote est celui de Windows (nvidia-smi le montre). Seul le kit (nvcc, bibliothèques) est installé.
# Le paquet cuda-toolkit d'Ubuntu (12.4) ne connaît pas les cartes RTX 50xx (sm_120) : ne pas l'utiliser.
# Journal : /var/log/installer_cuda.log ; fin réussie : la ligne « CUDA OK » et la version de nvcc.
set -euo pipefail
[ "${1:-}" = --help ] || [ "${1:-}" = -h ] && { sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
[ "$(id -u)" = 0 ] || { echo "ERREUR : lancer avec sudo"; exit 1; }
grep -qi microsoft /proc/version || { echo "ERREUR : ce script est pour WSL (sur un Linux normal : la page CUDA de NVIDIA pour cette distribution)"; exit 1; }
V=${1:-13-3}
exec > >(tee -a /var/log/installer_cuda.log) 2>&1
echo "$(date '+%F %T') installation de cuda-toolkit-$V"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
curl -fsSL -o "$T/k.deb" https://developer.download.nvidia.com/compute/cuda/repos/wsl-ubuntu/x86_64/cuda-keyring_1.1-1_all.deb
[ "$(dpkg-deb -f "$T/k.deb" Package)" = cuda-keyring ] || { echo "ERREUR : le paquet téléchargé n'est pas cuda-keyring"; exit 1; }
dpkg -i "$T/k.deb"
apt-get update -q
DEBIAN_FRONTEND=noninteractive apt-get install -y -q "cuda-toolkit-$V"
/usr/local/cuda/bin/nvcc --version | tail -2
echo "CUDA OK $(date '+%F %T')"
