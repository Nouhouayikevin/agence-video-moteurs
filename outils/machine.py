"""Réglages de LA MACHINE où l'on tourne (~/agence-video/machines/<hostname>.env), pour les scripts Python.
import machine; machine.charge()  -> remplit os.environ sans écraser ce qui y est déjà (même règle que machine.sh)."""
import os, socket, sys

def charge():
    nom = 'colab' if os.path.isdir('/content') else socket.gethostname()
    f = os.path.expanduser(f'~/agence-video/machines/{nom}.env')
    if os.path.exists(f):
        for ligne in open(f):
            ligne = ligne.split('#', 1)[0].strip()
            if '=' in ligne:
                k, v = (x.strip() for x in ligne.split('=', 1))
                if v and k not in os.environ:
                    os.environ[k] = v
    else:
        print(f'machine inconnue ({nom}) : copier machines/modele.env en machines/{nom}.env et le remplir (ENVIRONNEMENTS.md)', file=sys.stderr)
    for k, v in (('LEMO_ANGLE', 'vulkan'), ('WORKERS', '1'), ('GARDE_BATTERIE', '0')):
        os.environ.setdefault(k, v)
    return os.environ
