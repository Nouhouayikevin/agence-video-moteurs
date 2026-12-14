"""Who am I working on? Finds the episode from a folder (default: the current one), so the common tools need no episode name written in them.
    python3 ~/MyStudio/outils/episode.py [dossier]          -> shell lines:  eval "$(python3 ~/MyStudio/outils/episode.py)"
    import episode; e = episode.trouve()                     -> dict
Gives: EP (the video's folder: the episode, or LSOn inside it), CODE (L007, or LSO1), SLUG (L007-pnj-simulation), LANGUE (fr/en),
LONG (the long episode's folder), FR (the same episode in fr/: the EN film reuses its engine), LSO (1 if EP is an LSO).
Refuses (exit 1) outside an episode: a tool that guesses its episode writes in the wrong place.
"""
import os, re, sys


def trouve(d='.'):
    p = os.path.realpath(d)
    while p != '/':
        m = re.search(r'/[a-z_]+/(fr|en)/episodes/(([A-Z]\d{3})-[^/]+)(/(LSO\d))?$', p)   # any channel folder (nan_serieux, nahholdupreally…)
        if m:
            langue, slug, code, _, lso = m.groups()
            long_ = p[:m.start(4)] if lso else p
            return dict(EP=p, CODE=lso or code, SLUG=slug, LANGUE=langue, LONG=long_, FR=long_.replace(f'/{langue}/episodes/', '/fr/episodes/'),
                        LSO='1' if lso else '0', CODE_LONG=code)
        p = os.path.dirname(p)
    sys.exit(f'ERREUR : {os.path.realpath(d)} n\'est pas dans un épisode (<chaîne>/<fr|en>/episodes/<CODE>-<nom>[/LSOn])')


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help']): print(__doc__); sys.exit(0)
    if sys.argv[1:2] == ['--test']:
        import tempfile
        b = tempfile.mkdtemp(); os.makedirs(f'{b}/nan_serieux/en/episodes/L009-x-y/LSO2/03-voix')
        e = trouve(f'{b}/nan_serieux/en/episodes/L009-x-y/LSO2/03-voix')
        assert (e['CODE'], e['SLUG'], e['LANGUE'], e['LSO'], e['CODE_LONG']) == ('LSO2', 'L009-x-y', 'en', '1', 'L009'), e
        assert e['FR'].endswith('/fr/episodes/L009-x-y') and e['LONG'].endswith('/en/episodes/L009-x-y'), e
        print('episode.py : test OK'); sys.exit(0)
    for k, v in trouve(sys.argv[1] if len(sys.argv) > 1 else '.').items(): print(f"{k}='{v}'")
