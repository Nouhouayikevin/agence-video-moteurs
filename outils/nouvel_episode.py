"""Crée un épisode prêt à travailler, FR et EN (PRODUCTION.md, « Le dossier d'un épisode ») : dossiers d'étape, LSO1–4 pour une longue,
ETAT.md, 07-revue-technique/CHECKLIST.md (copiée du bloc « À COPIER » de PRODUCTION.md) et la durée visée tirée par outils/duree.py.
    python3 ~/MyStudio/outils/nouvel_episode.py L008 slug-du-sujet [--chaine nan_serieux] [--format longue|short|film]
Refuse si le dossier existe déjà (jamais écraser un épisode). Les scripts des étapes sont les outils communs (outils/LISEZMOI.md) :
on ne recopie rien d'un ancien épisode ; seuls les fichiers propres au sujet s'écrivent dans l'épisode (phrases.py, caler.py, son.py, film/…).
"""
import argparse, datetime, os, re, subprocess, sys

O = os.path.dirname(os.path.realpath(__file__)); STUDIO = os.path.realpath(f'{O}/../..')   # outils/ is moteurs/outils, inside the studio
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
    dirs = [f'{x.racine}/{x.chaine}/{l}/episodes/{nom}' for l in ('fr', 'en')]
    for d in dirs:
        if os.path.exists(d): sys.exit(f'ERREUR : {d} existe déjà (rien n\'est écrasé)')
    autres = [e for l in ('fr', 'en') for e in os.listdir(f'{x.racine}/{x.chaine}/{l}/episodes') if e.startswith(x.code + '-')] if os.path.isdir(f'{x.racine}/{x.chaine}/fr/episodes') else []
    if autres: sys.exit(f'ERREUR : le code {x.code} est déjà pris ({autres[0]})')
    try: duree = subprocess.run([sys.executable, f'{O}/duree.py', fmt], capture_output=True, text=True, timeout=30).stdout.strip().splitlines()[:1]
    except Exception as e: duree = [f'(duree.py : {e})']
    jour = datetime.date.today().isoformat(); ck = checklist()
    for d, l in zip(dirs, ('fr', 'en')):
        for e in ETAPES: os.makedirs(f'{d}/{e}')
        if fmt != 'short':
            for n in range(1, 5):
                for e in ETAPES: os.makedirs(f'{d}/LSO{n}/{e}')
        open(f'{d}/ETAT.md', 'w').write(f"""# {nom} — ETAT
Format : {fmt} · Langue : {l} · Durée visée : {duree[0] if duree else '?'}
Créé le {jour} par `outils/nouvel_episode.py`.
Étape en cours : **0 Sujet**

| Étape | Statut | Validé par Kev | Notes |
|---|---|---|---|
""" + ''.join(f"| {e} | à faire | — | |\n" for e in ['0 Sujet 🔒', '1 Recherche', '2 Script 🔒', '3 Voix 🔒', '4 Découpage', '5 Rendu', '6 Musique et effets sonores', '7 Revue technique', '8 Revue de Kev 🔒', '9 Export 🔒']))
        open(f'{d}/07-revue-technique/CHECKLIST.md', 'w').write(f'# {nom} ({l.upper()}) — checklist de fin (copiée de PRODUCTION.md le {jour})\n\n```\n{ck}```\n')
    for d in dirs: print(d)
    return dirs


if __name__ == '__main__':
    if sys.argv[1:2] == ['--test']:
        import tempfile, shutil
        r = tempfile.mkdtemp(); os.makedirs(f'{r}/nan_serieux/fr/episodes/L001-ancien'); os.makedirs(f'{r}/nan_serieux/en/episodes')
        d = main(['L099', 'test-sujet', '--racine', r])
        assert os.path.isdir(f'{d[1]}/LSO4/09-export') and 'AVANT DE COMMENCER' in open(f'{d[0]}/07-revue-technique/CHECKLIST.md').read()
        for bad in (['L099', 'test-sujet'], ['L001', 'autre'], ['X1', 'a'], ['L100', 'Pas Bon']):
            try: main(bad + ['--racine', r]); raise AssertionError(f'{bad} accepté')
            except SystemExit as e: assert str(e).startswith('ERREUR'), e
        shutil.rmtree(r); print('nouvel_episode.py : test OK')
    else: main()
