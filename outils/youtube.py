#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["google-api-python-client>=2.150", "google-auth-oauthlib>=1.2"]
# ///
"""Posts our videos on YouTube (MEMOIRE P13, PUBLICATION.md §0): calendar, upload, thumbnail, .srt, then local clean-up.

    outils/youtube.py connexion fr|en             # once per channel: Kev signs in (OAuth), the token stays in ~/.config/mystudio/youtube/
    outils/youtube.py qui                         # which channel each token opens (refuses a token on the wrong channel)
    outils/youtube.py calendrier <ep>… [--debut AAAA-MM-JJ] [--heure 17:00]
                                                  # proposes the dates (GUIDE-MAISON §8: long on Saturday, one short a day, 17:00) -> <ep>/09-export/publication.json + a table for Kev
    outils/youtube.py valider <ep>… --ok "<Kev's words>"   # only after Kev's final OK AND his OK on the calendar
    outils/youtube.py envoyer <ep>…               # checks, then uploads every video PRIVATE with publishAt (+ thumbnail, .srt); resumes where it stopped
    outils/youtube.py etat <ep>…                  # what YouTube says (processing, privacy, scheduled date, link)
    outils/youtube.py effacer <ep>…               # deletes the local .mp4 of every video YouTube has finished processing
  Channel housekeeping (MEMOIRE P4, only what Kev asked):
    outils/youtube.py liste fr|en                 # every upload: id, privacy, date, title -> also <channel>/veille/brut/<date>/videos-<lang>.json
    outils/youtube.py prive fr|en <id>…           # set these videos private (a scheduled one stays private: its publishAt is removed)
    outils/youtube.py public fr|en <id>…          # make these videos public now (only on Kev's OK)
    outils/youtube.py titre fr|en <id> "<titre>"  # change a title (100 characters at most, not only hashtags)
    outils/youtube.py playlist fr|en "<nom>" [<id>…]   # create the public playlist if missing, add the videos not yet in it
    outils/youtube.py accueil fr|en <id>          # the channel trailer shown to non-subscribers
    outils/youtube.py profil fr|en <description.txt> "<mot clé, mot clé…>"   # channel description (1000 chars max) and keywords
    outils/youtube.py banniere fr|en <image.png>  # channel banner (2560×1440, < 6 MB; the texts inside the centre 1546×423)
    outils/youtube.py essai fr|en [long]          # A-to-Z test (vertical Short, or 16:9 with « long »): a 3 s video « TEST MyStudio » uploaded private + scheduled, thumbnail, .srt,
                                                  # read back, added to a playlist, then deleted (only videos titled « TEST MyStudio… » can be deleted)

<ep> = an episode folder (nan_serieux/fr/episodes/L009-… ; the EN channel lives in youdhateithere/en/episodes/). The channel comes from the path (/fr/ or /en/).
Files: the deliverables arranged by outils/livrer.py (LIVRABLES of the machine, else the episode); texts from 09-export/<name>-textes.md.
Keys: ~/.config/mystudio/youtube/client.json (OAuth desktop client, from Google Cloud) and <fr|en>.json (tokens). Never in Git.
Setup and lessons: INSTALLATION.md « YouTube ». Quota: a refused request (quota) saves the state; `envoyer` again the next day resumes.
"""
import sys
if __name__ == '__main__' and {'-h', '--help'} & set(sys.argv[1:]): print(__doc__); raise SystemExit   # help anywhere, nothing run
import datetime as dt, json, os, re
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent)); import machine; machine.charge()   # LIVRABLES

KEYS = Path.home() / '.config' / 'mystudio' / 'youtube'
CHAINES = {'fr': '@nanserieux', 'en': '@youdhateithere', 'sci': '@nanlascience'}   # sci : « nan (La science) », secondary channel of the same Google account (Kev, 2026-12-15), id UCboxj6zLW_Nx_1f4OXreMJA
ISO = {'fr': 'fr', 'en': 'en', 'sci': 'fr'}   # the language YouTube expects for each channel key
CHAINES_A_CONFIRMER = set()   # FR renamed by Kev on 2026-12-15 (was @nanserieuxla), same channel id ; GUIDE-MAISON §0 ; EN renamed « You'd Hate It Here » on 2026-12-14 (was @nahholdupreally)
SCOPES = ['https://www.googleapis.com/auth/youtube.upload', 'https://www.googleapis.com/auth/youtube.force-ssl',
          'https://www.googleapis.com/auth/yt-analytics.readonly']
PARIS = ZoneInfo('Europe/Paris')
ENTERTAINMENT = '24'


def die(msg): print(f'ERREUR : {msg}'); raise SystemExit(1)


# ---------- connexion ----------
def creds(lang, interactive=False):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    tok = KEYS / f'{lang}.json'
    c = Credentials.from_authorized_user_file(str(tok), SCOPES) if tok.exists() else None
    if c and c.expired and c.refresh_token:
        c.refresh(Request()); tok.write_text(c.to_json())
    if c and c.valid:
        return c
    if not interactive:
        die(f'chaîne {lang} pas connectée (ou jeton expiré) : outils/youtube.py connexion {lang}')
    from google_auth_oauthlib.flow import InstalledAppFlow
    if not (KEYS / 'client.json').exists():
        die(f'{KEYS}/client.json absent : identifiant OAuth « application de bureau » à télécharger de Google Cloud (INSTALLATION.md « YouTube »)')
    flow = InstalledAppFlow.from_client_secrets_file(str(KEYS / 'client.json'), SCOPES)
    print(f'Connexion de la chaîne {lang.upper()} ({CHAINES[lang]}) : ouvrir le lien ci-dessous, choisir le compte de CETTE chaîne.')
    c = flow.run_local_server(port=0, open_browser=False, prompt='consent', access_type='offline')
    KEYS.mkdir(parents=True, exist_ok=True); tok.write_text(c.to_json()); os.chmod(tok, 0o600)
    return c


def api(lang, name='youtube', ver='v3'):
    from googleapiclient.discovery import build
    return build(name, ver, credentials=creds(lang), cache_discovery=False)


def chaine(lang):
    r = api(lang).channels().list(part='snippet', mine=True).execute().get('items', [])
    return (r[0]['id'], r[0]['snippet'].get('customUrl', ''), r[0]['snippet']['title']) if r else (None, '', '')


def verifie_chaine(lang):
    cid, handle, titre = chaine(lang)
    if lang in CHAINES_A_CONFIRMER: print(f'  jeton {lang} : « {titre} » ({handle}) : écrire ce @ dans CHAINES de outils/youtube.py')
    elif handle.lower() != CHAINES[lang].lower():
        die(f'le jeton {lang} ouvre « {titre} » ({handle}), pas {CHAINES[lang]} : refaire « connexion {lang} » avec le bon compte')
    return cid


# ---------- the videos of an episode ----------
def langue(ep):
    return 'sci' if '/nan_serieux_science/' in str(ep.resolve()) else 'fr' if '/fr/' in str(ep.resolve()) else 'en' if '/en/' in str(ep.resolve()) else die(f'{ep} : ni /fr/ ni /en/ dans le chemin')


def videos(ep):
    """[(name, kind)] from the texts files of 09-export (in Git): long or S first, then extracts and LSO."""
    code = ep.name.split('-')[0]
    out = []
    for f in sorted((ep / '09-export').glob(f'{code}*-textes.md')):
        m = re.match(rf'{code}(?:-(E\d+|LSO\d+))?-textes\.md$', f.name)
        if not m: continue
        x = m.group(1)
        out.append((f'{code}-{x}' if x else code, 'extrait' if x and x[0] == 'E' else 'lso' if x else 'short' if code[0] == 'S' else 'longue'))
    if not out: die(f'{ep}/09-export : aucun <code>…-textes.md')
    return sorted(out, key=lambda v: (v[1] not in ('longue',), v[0]))


def dossiers(ep):
    """Where the deliverables are: LIVRABLES/<channel>/<lang>/<ep>/ first (videos moved there by livrer.py), then the episode."""
    liv, parts = os.environ.get('LIVRABLES'), ep.resolve().parts   # …/nan_serieux/fr/episodes/L007-…
    return [d for d in ([Path(liv) / parts[-4] / parts[-3] / ep.name] if liv else []) + [ep] if d.is_dir()]


def fichier(ep, nom, suffix):
    for d in dossiers(ep):
        hits = []
        if suffix in ('.mp4', '.srt') and '-' not in nom and (d / nom).is_dir():   # long / S: <CODE>/<CODE>-slug.mp4 and .srt
            hits = [p for p in (d / nom).glob(f'{nom}-*{suffix}') if 'telephone' not in p.name]
        if not hits and not (suffix == '.mp4' and '-' not in nom):
            hits = [p for p in d.rglob(f'{nom}{suffix}') if 'telephone' not in p.name]
        if hits: return max(hits, key=lambda p: p.stat().st_mtime)
    return None


def textes(ep, nom):
    f = ep / '09-export' / f'{nom}-textes.md'
    t = f.read_text()
    titre = re.search(r'^\*\*Titre\*\* *: *(.+)$', t, re.M)
    desc = re.search(r'^\*\*Description\*\* *:[ \t]*(.*?)(?=^\*\*(?:Tags|Le test)|^## |\Z)', t, re.M | re.S)
    tags = re.search(r'^\*\*Tags\*\* *: *(.+)$', t, re.M)
    return (titre.group(1).strip() if titre else '', desc.group(1).strip() if desc else '',
            [x.strip() for x in tags.group(1).split(',') if x.strip()] if tags else [])


# ---------- checks before upload (PUBLICATION.md §0) ----------
HASH = re.compile(r'(?<![\w&])#\S*')


def controles(ep, v, plan, quand):
    """-> list of problems (empty = OK)."""
    nom = v['nom']; P = []
    titre, desc, tags = textes(ep, nom)
    if not titre: P.append('pas de titre')
    elif not re.sub(r'#\S+', '', titre).strip(): P.append('titre fait seulement de hashtags')
    if len(titre) > 100: P.append(f'titre de {len(titre)} caractères (100 au plus)')
    if not desc: P.append('pas de description')
    h = HASH.findall(f'{titre}\n{desc}')
    bad = [x for x in h if not re.fullmatch(r'#\w+', x)]
    if bad: P.append(f'hashtag(s) cassé(s) : {" ".join(bad)} (pas d\'espace, de virgule ni de ponctuation dedans)')
    if not 3 <= len(h) <= 5: P.append(f'{len(h)} hashtag(s) : il en faut 3 à 5 qui parlent du sujet')
    if sum(len(x) + 1 for x in tags) > 480: P.append('tags trop longs (500 caractères au plus)')
    mp4, mini, srt = fichier(ep, nom, '.mp4'), fichier(ep, nom, '-miniature.jpg'), fichier(ep, nom, '.srt')
    for f, k in ((mp4, '.mp4'), (mini, 'miniature'), (srt, '.srt')):
        if not f: P.append(f'{k} introuvable')
    if mini and mini.stat().st_size > 2_000_000: P.append('miniature > 2 Mo (refusée par YouTube)')
    cf = ep / '07-revue-technique' / 'CONTROLE-FINAL.md'
    if not cf.exists() or not re.search(r'contrôle final : 0 KO', cf.read_text()):
        P.append('07-revue-technique/CONTROLE-FINAL.md absent ou pas à 0 KO')
    elif mp4 and cf.stat().st_mtime < mp4.stat().st_mtime:
        P.append('la vidéo est plus récente que le contrôle final : relancer controle_final.py')
    if quand <= dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15):
        P.append(f'date {v["date"]} déjà passée (la vidéo sortirait tout de suite) : refaire le calendrier')
    return P


# ---------- calendar ----------
def plan_file(ep): return ep / '09-export' / 'publication.json'


def charge_plan(ep):
    f = plan_file(ep)
    return json.loads(f.read_text()) if f.exists() else die(f'{f} absent : outils/youtube.py calendrier {ep}')


def sauve_plan(ep, p): plan_file(ep).write_text(json.dumps(p, ensure_ascii=False, indent=1) + '\n')


def jours_pris(episodes, sauf):
    """Days already holding a short on this channel (other episodes' calendars, in the same <channel>/<lang>/episodes folder)."""
    pris = set()
    for f in episodes.glob('*/09-export/publication.json'):
        if f.parent.parent.resolve() in sauf: continue
        pris |= {v['date'] for v in json.loads(f.read_text())['videos'] if v['type'] != 'longue'}
    return pris


def calendrier(eps, debut, heure):
    lang = {langue(e) for e in eps}
    if len(lang) != 1: die('un calendrier par chaîne : épisodes FR et EN à part')
    lang = lang.pop()
    today = dt.date.today()
    d0 = dt.date.fromisoformat(debut) if debut else today + dt.timedelta(days=(5 - today.weekday()) % 7 or 7)   # next Saturday (GUIDE-MAISON §8, 2026-12-14)
    if d0 <= today: die('--debut doit être dans le futur')
    tous = {e: videos(e) for e in eps}
    groupes = [[(e, n, k) for e in eps for n, k in tous[e] if k == kind] for kind in ('short', 'lso', 'extrait')]
    shorts = [g[i] for i in range(max(map(len, groupes))) for g in groupes if i < len(g)]   # round robin: S, LSO, extract, S, …
    pris, jour, P = jours_pris(eps[0].resolve().parent, {e.resolve() for e in eps}), d0, {e: [] for e in eps}
    for e in eps:
        P[e] += [{'nom': n, 'type': k, 'date': d0.isoformat()} for n, k in tous[e] if k == 'longue']   # the long: the Friday
    for e, n, k in shorts:
        while jour.isoformat() in pris: jour += dt.timedelta(days=1)
        P[e].append({'nom': n, 'type': k, 'date': jour.isoformat()}); pris.add(jour.isoformat()); jour += dt.timedelta(days=1)
    for e in eps:
        old = {v['nom']: v for v in json.loads(plan_file(e).read_text())['videos']} if plan_file(e).exists() else {}
        if any(v.get('id') for v in old.values()): die(f'{e.name} : des vidéos sont déjà envoyées, calendrier figé (changer la date dans YouTube Studio)')
        for v in P[e]: v['titre'] = textes(e, v['nom'])[0]
        sauve_plan(e, {'chaine': lang, 'heure': heure, 'valide': None, 'videos': P[e]})
    print(f'Calendrier proposé, chaîne {lang.upper()} ({CHAINES[lang]}), à {heure} heure de Paris :')
    for v in sorted((v | {'ep': e.name} for e in eps for v in P[e]), key=lambda v: (v['date'], v['type'] != 'longue')):
        j = dt.date.fromisoformat(v['date'])
        print(f'  {["lun", "mar", "mer", "jeu", "ven", "sam", "dim"][j.weekday()]} {j:%d/%m}  {v["nom"]:<10} {v["type"]:<8} {v["titre"]}')
    print('À montrer à Kev ; après son OK (et son OK final des vidéos) : outils/youtube.py valider <ep>… --ok "<ses mots>"')


def valider(eps, ok):
    if not ok: die('--ok "<les mots de Kev>" obligatoire : on ne valide jamais à sa place')
    for e in eps:
        p = charge_plan(e); p['valide'] = {'le': dt.datetime.now(PARIS).isoformat(timespec='minutes'), 'ok': ok}; sauve_plan(e, p)
        print(f'{e.name} : calendrier validé')


# ---------- upload ----------
def quota(err):
    return getattr(err, 'resp', None) is not None and err.resp.status in (403, 429) and re.search(r'quota|uploadLimit|rateLimit', str(err), re.I)


def envoyer(eps):
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    for e in eps:
        p, lang = charge_plan(e), langue(e)
        if not p.get('valide'): die(f'{e.name} : calendrier pas validé par Kev (outils/youtube.py valider … --ok "…")')
        fr = Path(str(e.resolve()).replace('/en/episodes/', '/fr/episodes/'))
        if not ((e / '08-revue-kev' / 'OK-KEV').exists() or (fr / '08-revue-kev' / 'OK-KEV').exists()):
            die(f'{e.name} : pas d\'OK final de Kev (08-revue-kev/OK-KEV absent, comme pour livrer.py) : rien n\'est envoyé')
        todo = [v for v in sorted(p['videos'], key=lambda v: v['date']) if not {'video', 'miniature', 'srt'} <= set(v.get('faits', []))]
        quand = {v['nom']: dt.datetime.combine(dt.date.fromisoformat(v['date']), dt.time.fromisoformat(v.get('heure', p['heure'])), PARIS).astimezone(dt.timezone.utc) for v in todo}   # a video may have its own time (extracts at 12:00, the long at 17:00)
        pb = {v['nom']: controles(e, v, p, quand[v['nom']]) for v in todo if 'video' not in v.get('faits', [])}
        if any(pb.values()):
            for n, P in pb.items():
                for x in P: print(f'  KO {n} : {x}')
            die(f'{e.name} : rien envoyé, corriger d\'abord')
        if not todo: print(f'{e.name} : tout est déjà envoyé'); continue
        yt = api(lang); verifie_chaine(lang)
        for v in todo:
            n, faits = v['nom'], v.setdefault('faits', [])
            try:
                if 'video' not in faits:
                    titre, desc, tags = textes(e, n); mp4 = fichier(e, n, '.mp4')
                    body = {'snippet': {'title': titre, 'description': desc, 'tags': tags, 'categoryId': ENTERTAINMENT,
                                        'defaultLanguage': ISO[lang], 'defaultAudioLanguage': ISO[lang]},
                            'status': {'privacyStatus': 'private', 'publishAt': quand[n].isoformat().replace('+00:00', 'Z'),
                                       'selfDeclaredMadeForKids': False, 'embeddable': True}}
                    req = yt.videos().insert(part='snippet,status', body=body, media_body=MediaFileUpload(str(mp4), chunksize=16 << 20, resumable=True))
                    r = None
                    while r is None:
                        st, r = req.next_chunk()
                        if st: print(f'  {n} : envoi {st.progress():.0%}', flush=True)
                    v.update(id=r['id'], fichier=str(mp4), envoye=dt.datetime.now(PARIS).isoformat(timespec='minutes')); faits.append('video'); sauve_plan(e, p)
                    print(f'  {n} : envoyée, privée, sortie {v["date"]} {v.get("heure", p["heure"])} → https://youtu.be/{r["id"]}')
                if 'miniature' not in faits:
                    import time   # YouTube refuses a thumbnail before the video is processed (tested 2026-12-14): wait up to 10 min, else the next `envoyer` retries
                    for _ in range(60):
                        if yt.videos().list(part='status', id=v['id']).execute()['items'][0]['status']['uploadStatus'] == 'processed': break
                        time.sleep(10)
                    try:
                        yt.thumbnails().set(videoId=v['id'], media_body=MediaFileUpload(str(fichier(e, n, '-miniature.jpg')))).execute(); faits.append('miniature')
                    except HttpError as x:
                        if quota(x): raise
                        v['miniature_refusee'] = str(x)[:200]; faits.append('miniature')   # a Short may refuse it, or the channel is not verified: noted, not blocking
                        print(f'  {n} : miniature refusée ({x.resp.status}) : noté dans publication.json')
                    sauve_plan(e, p)
                if 'srt' not in faits:
                    yt.captions().insert(part='snippet', body={'snippet': {'videoId': v['id'], 'language': ISO[lang], 'name': ''}},
                                         media_body=MediaFileUpload(str(fichier(e, n, '.srt')), mimetype='application/octet-stream')).execute()
                    faits.append('srt'); sauve_plan(e, p)
            except HttpError as x:
                sauve_plan(e, p)
                if quota(x): die(f'quota YouTube du jour atteint à {n} ({x.resp.status}) : tout est gardé, relancer « envoyer » demain')
                raise
        print(f'{e.name} : {len(todo)} vidéo(s) traitée(s), toutes privées jusqu\'à leur date')


def etat(eps, quiet=False):
    out = {}
    for e in eps:
        p = charge_plan(e); ids = [v['id'] for v in p['videos'] if v.get('id')]
        if not ids: print(f'{e.name} : rien d\'envoyé'); continue
        yt, info = api(p['chaine']), {}
        for i in range(0, len(ids), 50):
            for it in yt.videos().list(part='status,processingDetails', id=','.join(ids[i:i + 50])).execute().get('items', []):
                info[it['id']] = it
        for v in p['videos']:
            it = info.get(v.get('id'))
            out[v.get('id')] = it
            if quiet: continue
            if not v.get('id'): print(f'  {v["nom"]:<10} pas envoyée'); continue
            if not it: print(f'  {v["nom"]:<10} {v["id"]} INTROUVABLE sur YouTube (effacée ?)'); continue
            s = it['status']
            print(f'  {v["nom"]:<10} {s["uploadStatus"]:<9} {s["privacyStatus"]:<8} sortie {s.get("publishAt", "—")}  https://youtu.be/{v["id"]}'
                  f'{"  (mp4 local effacé)" if v.get("efface") else ""}{"  miniature refusée" if v.get("miniature_refusee") else ""}')
    return out


def effacer(eps):
    for e in eps:
        p, info, gain = charge_plan(e), etat([e], quiet=True), 0
        for v in p['videos']:
            it, f = info.get(v.get('id')), Path(v.get('fichier') or '/nonexistent')
            if v.get('efface') or not it: continue
            if it['status']['uploadStatus'] != 'processed': print(f'  {v["nom"]} : YouTube n\'a pas fini ({it["status"]["uploadStatus"]}), gardée'); continue
            if f.exists(): gain += f.stat().st_size; f.unlink()
            v['efface'] = True; sauve_plan(e, p)
        print(f'{e.name} : {gain / 1e9:.2f} Go libérés')


DOSSIER = {'fr': 'nan_serieux', 'en': 'youdhateithere', 'sci': 'nan_serieux_science'}


def liste(lang):
    yt = api(lang); up = yt.channels().list(part='contentDetails', mine=True).execute()['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    ids, tok = [], None
    while True:
        r = yt.playlistItems().list(part='contentDetails', playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i['contentDetails']['videoId'] for i in r['items']]; tok = r.get('nextPageToken')
        if not tok: break
    V = []
    for i in range(0, len(ids), 50):
        V += yt.videos().list(part='snippet,status,contentDetails', id=','.join(ids[i:i + 50])).execute()['items']
    out = [{'id': v['id'], 'prive': v['status']['privacyStatus'], 'sortie': v['status'].get('publishAt') or v['snippet']['publishedAt'], 'duree': v['contentDetails']['duration'], 'titre': v['snippet']['title']} for v in V]
    for v in sorted(out, key=lambda v: v['sortie']): print(f"  {v['id']}  {v['prive']:<8} {v['sortie'][:10]}  {v['duree']:<9} {v['titre']}")
    f = Path.home() / 'MyStudio' / DOSSIER[lang] / 'veille' / 'brut' / dt.date.today().isoformat() / f'videos-{lang}.json'
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(out, ensure_ascii=False, indent=1)); print(f'{len(out)} vidéos (gardé : {f})')


def prive(lang, ids, etat='private'):
    yt = api(lang); verifie_chaine(lang)
    for v in yt.videos().list(part='status', id=','.join(ids)).execute()['items']:
        st = {k: v['status'][k] for k in ('embeddable', 'license', 'publicStatsViewable', 'selfDeclaredMadeForKids') if k in v['status']}
        yt.videos().update(part='status', body={'id': v['id'], 'status': dict(st, privacyStatus=etat)}).execute()   # no publishAt: a scheduled video stays as set
        print(f"  {v['id']} : {'privée' if etat == 'private' else 'publique'} (était {v['status']['privacyStatus']}{', programmée' if v['status'].get('publishAt') else ''})")


def titre(lang, vid, new):
    if not new or not re.sub(r'#\S+', '', new).strip() or len(new) > 100: die('titre vide, fait de hashtags, ou de plus de 100 caractères')
    yt = api(lang); verifie_chaine(lang); v = yt.videos().list(part='snippet', id=vid).execute()['items'][0]; s = v['snippet']
    body = {'id': vid, 'snippet': {k: s[k] for k in ('categoryId', 'description', 'tags', 'defaultLanguage', 'defaultAudioLanguage') if k in s} | {'title': new}}
    yt.videos().update(part='snippet', body=body).execute(); print(f"  {vid} : « {s['title']} » → « {new} »")


def playlist(lang, nom, ids):
    yt = api(lang); verifie_chaine(lang)
    P = [p for p in yt.playlists().list(part='snippet', mine=True, maxResults=50).execute()['items'] if p['snippet']['title'] == nom]
    pid = P[0]['id'] if P else yt.playlists().insert(part='snippet,status', body={'snippet': {'title': nom, 'defaultLanguage': ISO[lang]}, 'status': {'privacyStatus': 'public'}}).execute()['id']
    if not P: print(f'  playlist « {nom} » créée : https://www.youtube.com/playlist?list={pid}')
    import time
    from googleapiclient.errors import HttpError
    deja = {i['contentDetails']['videoId'] for i in yt.playlistItems().list(part='contentDetails', playlistId=pid, maxResults=50).execute()['items']} if P else set()   # a brand-new playlist is not readable yet
    for vid in ids:
        if vid in deja: continue
        for essai in range(6):   # a new playlist answers 404 for a few seconds
            try: yt.playlistItems().insert(part='snippet', body={'snippet': {'playlistId': pid, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}).execute(); break
            except HttpError as x:
                if x.resp.status != 404 or essai == 5: raise
                time.sleep(5)
        print(f'  {vid} ajoutée à « {nom} »')


def accueil(lang, vid):
    yt = api(lang); cid = verifie_chaine(lang)
    b = yt.channels().list(part='brandingSettings', id=cid).execute()['items'][0]['brandingSettings']
    b.setdefault('channel', {})['unsubscribedTrailer'] = vid
    yt.channels().update(part='brandingSettings', body={'id': cid, 'brandingSettings': {'channel': b['channel']}}).execute()
    print(f'  vidéo d\'accueil (non-abonnés) : {vid}')


def profil(lang, fichier, mots):
    desc = Path(fichier).read_text().strip()
    if len(desc) > 1000: die(f'description de {len(desc)} caractères (1 000 au plus)')
    yt = api(lang); cid = verifie_chaine(lang)
    b = yt.channels().list(part='brandingSettings', id=cid).execute()['items'][0]['brandingSettings'].get('channel', {})
    kw = ' '.join(f'"{k.strip()}"' if ' ' in k.strip() else k.strip() for k in mots.split(',') if k.strip())
    b.update(description=desc, keywords=kw)
    yt.channels().update(part='brandingSettings', body={'id': cid, 'brandingSettings': {'channel': b}}).execute()
    print(f'  description ({len(desc)} car.) et mots clés posés sur {CHAINES[lang]}')


def banniere(lang, image):
    from googleapiclient.http import MediaFileUpload
    if Path(image).stat().st_size > 6_000_000: die('bannière > 6 Mo')
    yt = api(lang); cid = verifie_chaine(lang)
    url = yt.channelBanners().insert(media_body=MediaFileUpload(str(image), mimetype='image/png')).execute()['url']
    b = yt.channels().list(part='brandingSettings', id=cid).execute()['items'][0]['brandingSettings']
    yt.channels().update(part='brandingSettings', body={'id': cid, 'brandingSettings': {'channel': b.get('channel', {}), 'image': {'bannerExternalUrl': url}}}).execute()
    print(f'  bannière posée sur {CHAINES[lang]}')


def essai(lang, long=False):
    """Each step prints OK or KO; the test video is always deleted at the end, even after a KO."""
    import subprocess, tempfile, time
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    d = Path(tempfile.mkdtemp()); mp4, jpg, srt = d / 'test.mp4', d / 'test.jpg', d / 'test.srt'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f"testsrc2=s={'1920x1080' if long else '1080x1920'}:r=24:d=3", '-f', 'lavfi', '-i', 'sine=f=440:d=3', '-shortest', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(mp4)], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=1280x720', '-frames:v', '1', str(jpg)], check=True)
    srt.write_text('1\n00:00:00,000 --> 00:00:02,500\nTest MyStudio\n')
    yt = api(lang); verifie_chaine(lang); R, vid = [], None
    ok = lambda k, d='': (R.append(('OK', k)), print(f'  OK  {k} {d}'))
    ko = lambda k, x: (R.append(('KO', k)), print(f'  KO  {k} : {str(x)[:200]}'))
    try:
        quand = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)).replace(microsecond=0)
        r = yt.videos().insert(part='snippet,status', body={'snippet': {'title': 'TEST MyStudio (à supprimer)', 'description': 'Essai automatique #science #test #mystudio', 'categoryId': ENTERTAINMENT},
                               'status': {'privacyStatus': 'private', 'publishAt': quand.isoformat().replace('+00:00', 'Z'), 'selfDeclaredMadeForKids': False}},
                               media_body=MediaFileUpload(str(mp4), resumable=True)).execute()
        vid = r['id']; ok('envoi privé + programmation', f'https://youtu.be/{vid}')
        try: yt.captions().insert(part='snippet', body={'snippet': {'videoId': vid, 'language': ISO[lang], 'name': ''}}, media_body=MediaFileUpload(str(srt), mimetype='application/octet-stream')).execute(); ok('sous-titres .srt')
        except HttpError as x: ko('sous-titres .srt', x)
        for i in range(12):
            s = yt.videos().list(part='status,processingDetails', id=vid).execute()['items'][0]
            if s['status']['uploadStatus'] == 'processed': break
            time.sleep(10)
        try: yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(jpg))).execute(); ok('miniature')
        except HttpError as x: ko('miniature (chaîne vérifiée par téléphone ? youtube.com/verify)', x)
        ok('relecture', f"({s['status']['uploadStatus']}, {s['status']['privacyStatus']}, sortie {s['status'].get('publishAt')})") if s['status'].get('publishAt') else ko('relecture', 'publishAt absent')
        try:
            yt.videos().update(part='snippet', body={'id': vid, 'snippet': {'title': 'TEST MyStudio (à supprimer) titre changé', 'categoryId': ENTERTAINMENT}}).execute(); ok('changement de titre')
        except HttpError as x: ko('changement de titre', x)
    except HttpError as x: ko('envoi', x)
    finally:
        if vid:
            t = yt.videos().list(part='snippet', id=vid).execute()['items'][0]['snippet']['title']
            if t.startswith('TEST MyStudio'): yt.videos().delete(id=vid).execute(); ok('suppression de la vidéo test')
            else: ko('suppression', f'titre inattendu « {t} » : rien supprimé')
    print(f"essai : {sum(s == 'OK' for s, _ in R)} OK, {sum(s == 'KO' for s, _ in R)} KO")


def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    cmd, rest = a[0], a[1:]
    opt = lambda k, d=None: rest[rest.index(k) + 1] if k in rest else d
    eps = [Path(x) for x in rest if not x.startswith('--') and x not in {opt('--debut'), opt('--heure'), opt('--ok')}] if cmd not in ('liste', 'prive', 'public', 'titre', 'playlist', 'accueil', 'essai', 'profil', 'banniere', 'connexion', 'qui') else []
    for e in eps:
        if not (e / '09-export').is_dir(): die(f'{e} : pas un dossier d\'épisode')
    if cmd in ('liste', 'prive', 'public', 'titre', 'playlist', 'accueil', 'essai', 'profil', 'banniere'):
        if not rest or rest[0] not in CHAINES: die(f'{cmd} fr|en …')
        lang, R2 = rest[0], rest[1:]
        if cmd == 'liste': return liste(lang)
        if cmd == 'essai': return essai(lang, long='long' in R2)
        if cmd == 'accueil': return accueil(lang, R2[0]) if R2 else die('accueil fr <id>')
        if cmd == 'profil': return profil(lang, R2[0], R2[1] if len(R2) > 1 else '') if R2 else die('profil fr <description.txt> "<mots clés>"')
        if cmd == 'banniere': return banniere(lang, R2[0]) if R2 else die('banniere fr <image.png>')
        if cmd in ('prive', 'public'): return prive(lang, R2, 'private' if cmd == 'prive' else 'public') if R2 else die(f'{cmd} fr <id>…')
        if cmd == 'titre': return titre(lang, R2[0], R2[1] if len(R2) > 1 else '') if R2 else die('titre fr <id> "<titre>"')
        return playlist(lang, R2[0], R2[1:]) if R2 else die('playlist fr "<nom>" [<id>…]')
    if cmd == 'connexion':
        lang = rest[0] if rest and rest[0] in CHAINES else die('connexion fr|en')
        creds(lang, interactive=True); print(f'connectée : {verifie_chaine(lang)} ({CHAINES[lang]})')
    elif cmd == 'qui':
        for lang in CHAINES:
            try: print(f'{lang} : {chaine(lang)}')
            except SystemExit: pass
    elif cmd == 'calendrier': calendrier(eps, opt('--debut'), opt('--heure', '17:00'))
    elif cmd == 'valider': valider(eps, opt('--ok'))
    elif cmd == 'envoyer': envoyer(eps)
    elif cmd == 'etat': etat(eps)
    elif cmd == 'effacer': effacer(eps)
    elif cmd == '--test': test()
    else: die(f'commande inconnue : {cmd} (--help)')


def test():
    """Self-check of the parsing and hashtag rules, no network."""
    import tempfile
    d = Path(tempfile.mkdtemp()) / 'nan_serieux' / 'fr' / 'episodes' / 'L099-essai'; (d / '09-export').mkdir(parents=True)
    (d / '09-export' / 'L099-textes.md').write_text('# x\n\n**Titre** : Un vrai titre\n\n**Description** :\nLigne 1 #GTA6 #PNJ #Jeu\n\nChapitres :\n0:00 a\n\n**Tags** : a, b c\n\n## Fichiers\n')
    (d / '09-export' / 'L099-E1-textes.md').write_text('**Titre** : #GTA6 #PNJ\n\n**Description** : Texte #GTA 6 #PNJ, #x\n\n## Fichiers\n')
    assert videos(d) == [('L099', 'longue'), ('L099-E1', 'extrait')], videos(d)
    t, desc, tags = textes(d, 'L099'); assert t == 'Un vrai titre' and desc.startswith('Ligne 1') and '0:00 a' in desc and tags == ['a', 'b c'], (t, desc, tags)
    assert 'Fichiers' not in desc
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)
    P = controles(d, {'nom': 'L099-E1', 'date': 'x'}, {}, later)
    assert any('seulement de hashtags' in x for x in P) and any('cassé' in x and '#PNJ,' in x for x in P), P
    P = controles(d, {'nom': 'L099', 'date': 'x'}, {}, later)
    assert not any('hashtag' in x for x in P) and any('.mp4' in x for x in P), P
    print('youtube.py --test : OK')


if __name__ == '__main__':
    main()
