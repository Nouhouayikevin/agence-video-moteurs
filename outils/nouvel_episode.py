"""Crée un épisode prêt à travailler, FR et EN (PRODUCTION.md, « Le dossier d'un épisode ») : dossiers d'étape, LSO1–4 pour une longue,
ETAT.md, 07-revue-technique/CHECKLIST.md (copiée du bloc « À COPIER » de PRODUCTION.md) et la durée maximum lue par outils/duree.py.
    python3 ~/MyStudio/outils/nouvel_episode.py L008 slug-du-sujet [--chaine nan_serieux] [--format longue|short|film]
Refuse si le dossier existe déjà (jamais écraser un épisode). Les scripts des étapes sont les outils communs (outils/LISEZMOI.md) :
on ne recopie rien d'un ancien épisode (Kev, 2026-12-13 : aucune vidéo ne sert de modèle). Longue et film : l'épisode reçoit les gabarits
vierges de ses fichiers de données (03-voix/voix_sujet.py, 04-decoupage/plans_sujet.py, 05-rendu/reels_sujet.py, 06-son/son_sujet.py,
06-son/bruitages_sujet.py, 09-export/extraits_sujet.py ; LSOn/04-decoupage/plans.py, 05-rendu/textes.js, plans3d.js, reels_sujet.py) et,
en FR, le film 05-rendu/film/ : les moteurs de référence (style-pixel/code, style-hd2d/code) + le gabarit du réalisateur (main.js) et des
décors 3D (hd2d.js) ; le film EN se recopie du FR au premier build_long.sh. Short original : dossiers, ETAT et checklist seulement.
"""
import argparse, datetime, os, re, subprocess, sys

O = os.path.dirname(os.path.realpath(__file__)); STUDIO = os.path.realpath(f'{O}/../..')   # outils/ is moteurs/outils, inside the studio
GAB = {   # gabarit (outils/) → fichier de l'épisode
    'gabarit_voix_sujet.py': '03-voix/voix_sujet.py', 'gabarit_plans_sujet.py': '04-decoupage/plans_sujet.py', 'gabarit_reels_sujet.py': '05-rendu/reels_sujet.py',
    'gabarit_son_sujet.py': '06-son/son_sujet.py', 'gabarit_bruitages_sujet.py': '06-son/bruitages_sujet.py', 'gabarit_extraits_sujet.py': '09-export/extraits_sujet.py'}
GAB_LSO = {'gabarit_lso_plans.py': '04-decoupage/plans.py', 'gabarit_lso_textes.js': '05-rendu/textes.js', 'gabarit_lso_plans3d.js': '05-rendu/plans3d.js',
           'gabarit_reels_sujet.py': '05-rendu/reels_sujet.py'}
MOTEURS = {   # le film : moteurs de référence (chemins depuis la chaîne) → film/
    'style-pixel/code/px.js': 'px.js', 'style-pixel/code/font.js': 'font.js', 'style-pixel/code/art.js': 'art.js', 'style-pixel/code/kit.js': 'kit.js',
    'style-hd2d/code/voxel.js': 'voxel.js', 'style-hd2d/code/decor-voxel.js': 'decor-voxel.js', 'style-hd2d/code/hd/px.js': 'hd/px.js',
    'style-hd2d/code/hd/fx.js': 'hd/fx.js', 'style-hd2d/code/hd/post_ts.js': 'hd/post_ts.js', 'style-hd2d/code/hd/ciel.js': 'hd/ciel.js',
    'style-hd2d/code/hd/lointain.js': 'hd/lointain.js', 'style-pixel/code/gabarit-main.js': 'main.js', 'style-hd2d/code/gabarit-hd2d.js': 'hd2d.js'}


def film(d, chaine, nom, fmt):
    import shutil
    os.makedirs(f'{d}/05-rendu/film/hd')
    for a, b in MOTEURS.items(): shutil.copy(f'{STUDIO}/{chaine}/{a}', f'{d}/05-rendu/film/{b}')
    open(f'{d}/05-rendu/film/index.html', 'w').write(f'''<!doctype html>
<html><head><meta charset="utf-8"><title>{nom}</title>
<style>html,body{{margin:0;background:#000;overflow:hidden}}#stage,#c{{position:absolute;left:0;top:0}}canvas{{display:block}}#c{{image-rendering:pixelated}}</style>
<script type="importmap">{{"imports":{{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}}}</script>
</head><body><div id="stage"></div><canvas id="c" width="1920" height="1080"></canvas>
<script type="module">globalThis.FORMAT = '16:9'; import('./main.js');</script></body></html>
''')


ETAPES = ['00-sujet', '01-recherche', '02-script', '03-voix', '04-decoupage', '05-rendu', '06-son', '07-revue-technique', '08-revue-kev', '09-export']


def checklist():
    t = open(f'{STUDIO}/PRODUCTION.md', encoding='utf-8').read()
    m = re.search(r'```\n(À COPIER dans 07-revue-technique/CHECKLIST\.md.*?)```', t, re.S)
    assert m, 'PRODUCTION.md : bloc « À COPIER dans 07-revue-technique/CHECKLIST.md » introuvable'
    return m.group(1)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('code'); a.add_argument('slug'); a.add_argument('--chaine', default='nan_serieux')
    a.add_argument('--format', choices=['longue', 'short', 'film'])
    a.add_argument('--racine', default=STUDIO, help=argparse.SUPPRESS)   # tests
    x = a.parse_args(argv)
    if not re.fullmatch(r'[LSF]\d{3}', x.code): sys.exit(f'ERREUR : code « {x.code} » : une lettre L/S/F + 3 chiffres (L008)')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', x.slug): sys.exit(f'ERREUR : slug « {x.slug} » : minuscules, chiffres et tirets (pnj-simulation)')
    fmt = x.format or {'L': 'longue', 'S': 'short', 'F': 'film'}[x.code[0]]
    nom = f'{x.code}-{x.slug}'
    sys.path.insert(0, O); import duree; L = [l for l in ('fr', 'en') if l in duree.langues(x.chaine)] if os.path.exists(f'{duree.AGENCE}/{x.chaine}/formats.toml') else ['fr', 'en']   # only the channel's active languages
    try: nlso = duree.table(x.chaine)[fmt].get('lso', 4)   # formats.toml « lso = 0 » (science) : no empty LSO folders
    except (OSError, KeyError, SystemExit): nlso = 4
    dirs = [f'{x.racine}/{x.chaine}/{l}/episodes/{nom}' for l in L]
    for d in dirs:
        if os.path.exists(d): sys.exit(f'ERREUR : {d} existe déjà (rien n\'est écrasé)')
    autres = [e for l in L if os.path.isdir(f'{x.racine}/{x.chaine}/{l}/episodes') for e in os.listdir(f'{x.racine}/{x.chaine}/{l}/episodes') if e.startswith(x.code + '-')]   # only the channel's languages
    if autres: sys.exit(f'ERREUR : le code {x.code} est déjà pris ({autres[0]})')
    try: duree = subprocess.run([sys.executable, f'{O}/duree.py', '--chaine', x.chaine, fmt], capture_output=True, text=True, timeout=30).stdout.strip().splitlines()[:1]
    except Exception as e: duree = [f'(duree.py : {e})']
    jour = datetime.date.today().isoformat(); ck = checklist()
    for d, l in zip(dirs, L):
        for e in ETAPES: os.makedirs(f'{d}/{e}')
        if fmt != 'short':
            for n in range(1, nlso + 1):
                for e in ETAPES: os.makedirs(f'{d}/LSO{n}/{e}')
        open(f'{d}/ETAT.md', 'w').write(f"""# {nom} — ETAT
Format : {fmt} · Langue : {l} · Durée : {duree[0] if duree else '?'}
Créé le {jour} par `outils/nouvel_episode.py`.
Étape en cours : **0 Sujet**

| Étape | Statut | Validé par Kev | Notes |
|---|---|---|---|
""" + ''.join(f"| {e} | à faire | — | |\n" for e in ['0 Sujet 🔒', '1 Recherche', '2 Script 🔒', '3 Voix 🔒', '4 Découpage', '5 Rendu', '6 Musique et effets sonores', '7 Revue technique', '8 Revue de Kev 🔒', '9 Export 🔒']))
        if fmt != 'short':
            import shutil
            for a, b in GAB.items(): shutil.copy(f'{O}/{a}', f'{d}/{b}')
            for n in range(1, nlso + 1):
                for a, b in GAB_LSO.items(): shutil.copy(f'{O}/{a}', f'{d}/LSO{n}/{b}')
            if l == 'fr' and os.path.isdir(f'{STUDIO}/{x.chaine}/style-pixel'): film(d, x.chaine, nom, fmt)   # a channel without the pixel engines (science: style-3d/, copied by its own build) starts with an empty film
        open(f'{d}/07-revue-technique/CHECKLIST.md', 'w').write(f'# {nom} ({l.upper()}) — checklist de fin (copiée de PRODUCTION.md le {jour})\n\n```\n{ck}```\n')
    for d in dirs: print(d)
    return dirs


if __name__ == '__main__':
    if sys.argv[1:2] == ['--test']:
        import tempfile, shutil
        r = tempfile.mkdtemp(); os.makedirs(f'{r}/nan_serieux/fr/episodes/L001-ancien'); os.makedirs(f'{r}/nan_serieux/en/episodes')
        d = main(['L099', 'test-sujet', '--racine', r])
        assert os.path.isdir(f'{d[-1]}/LSO4/09-export') and 'AVANT DE COMMENCER' in open(f'{d[0]}/07-revue-technique/CHECKLIST.md').read()
        assert os.path.isfile(f'{d[0]}/05-rendu/film/hd/ciel.js') and os.path.isfile(f'{d[0]}/04-decoupage/plans_sujet.py') and os.path.isfile(f'{d[-1]}/LSO2/05-rendu/textes.js')
        import duree; assert len(d) == len([l for l in ('fr', 'en') if l in duree.langues()]), d   # one folder per active language
        if len(d) > 1: assert not os.path.exists(f'{d[1]}/05-rendu/film'), 'le film EN se recopie du FR au build'
        for bad in (['L099', 'test-sujet'], ['L001', 'autre'], ['X1', 'a'], ['L100', 'Pas Bon']):
            try: main(bad + ['--racine', r]); raise AssertionError(f'{bad} accepté')
            except SystemExit as e: assert str(e).startswith('ERREUR'), e
        shutil.rmtree(r); print('nouvel_episode.py : test OK')
    else: main()
