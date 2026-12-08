"""Le meilleur encodeur H.264 de la machine (Studio 2.0, 2026-12-08) : la carte NVIDIA (NVENC) si ffmpeg l'a et qu'elle répond, sinon le processeur.
    import encodeur; enc = encodeur.h264(17)        -> ['-c:v', 'h264_nvenc', …] ou ['-c:v', 'libx264', '-crf', '17', '-preset', 'medium']
    python3 outils/encodeur.py                       -> dit lequel est pris
Mesuré sur la RTX 5050 : 30 s de 1080p avec chromakey en 11 s au lieu de 36 s. ENCODEUR=cpu (machines/<hostname>.env ou variable) force le processeur.
Un seul encodeur pour tous les morceaux d'une vidéo : des morceaux recollés sans réencoder doivent venir du même encodeur.
"""
import functools, os, subprocess, sys


@functools.lru_cache(None)
def carte():
    if os.environ.get('ENCODEUR', '').lower() == 'cpu': return False
    try:   # a real 1-frame encode: the encoder listed is not enough (no driver, card busy)
        return subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=256x256:d=0.1', '-frames:v', '1', '-c:v', 'h264_nvenc', '-f', 'null', '-'],
                              capture_output=True, timeout=30).returncode == 0
    except Exception: return False


def h264(q=17):
    """Encoder arguments at quality q (CRF scale; NVENC gets q - 1: its constant-quality runs a little softer at the same number)."""
    if carte(): return ['-c:v', 'h264_nvenc', '-preset', 'p5', '-tune', 'hq', '-rc', 'vbr', '-cq', str(max(0, q - 1)), '-b:v', '0']
    return ['-c:v', 'libx264', '-crf', str(q), '-preset', 'medium']


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help']): print(__doc__); sys.exit(0)
    print('carte (NVENC)' if carte() else 'processeur (libx264)', ' '.join(h264()))
