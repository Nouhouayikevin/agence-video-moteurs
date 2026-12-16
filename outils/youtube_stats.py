#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["google-api-python-client>=2.150", "google-auth-oauthlib>=1.2"]
# ///
"""Reads our real YouTube numbers for the watch (VEILLE.md, the Bilan): one video in depth, or the whole channel.

    outils/youtube_stats.py video fr|en|sci <id | code like L009-E1>   # views, watch time, % watched, retention curve, age x sex,
                                                                    # countries, traffic sources, devices, subscribers, impressions + CTR
    outils/youtube_stats.py chaine fr|en|sci [--depuis AAAA-MM-JJ]      # one line per video, best first
    outils/youtube_stats.py portee fr|en|sci                            # impressions and click rate per video (Reporting API)

Impressions and click rate only exist in the Reporting API (reach reports, since 2026-01-15): the first `portee` creates the daily
report job; YouTube fills it within ~48 h (with past days), then every day. Age, sex and country are hidden by YouTube below a
minimum audience: an empty table means « too few viewers », not an error.
Every result is also saved as JSON in <channel>/veille/brut/<date>/youtube-<fr|en>-<what>.json (fr: nan_serieux, en: youdhateithere, sci: nan_serieux_science). Same login as outils/youtube.py.
"""
import sys
if __name__ == '__main__' and {'-h', '--help'} & set(sys.argv[1:]): print(__doc__); raise SystemExit   # help anywhere, nothing run
import csv, datetime as dt, io, json
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import youtube as Y

REACH = 'channel_reach_basic_a1'
DOSSIER = {'fr': 'nan_serieux', 'en': 'youdhateithere', 'sci': 'nan_serieux_science'}   # each channel its folder
BRUT = lambda lang: Path.home() / 'MyStudio' / DOSSIER[lang] / 'veille' / 'brut' / dt.date.today().isoformat()


def garde(lang, quoi, data):
    B = BRUT(lang); B.mkdir(parents=True, exist_ok=True); f = B / f'youtube-{lang}-{quoi}.json'
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1)); print(f'\n(gardé : {f})')


def q(lang, start, metrics, dims=None, filters=None, sort=None, n=None):
    """One Analytics query -> list of dicts."""
    a = dict(ids='channel==MINE', startDate=start, endDate=dt.date.today().isoformat(), metrics=metrics)
    for k, v in (('dimensions', dims), ('filters', filters), ('sort', sort), ('maxResults', n)):
        if v: a[k] = v
    r = Y.api(lang, 'youtubeAnalytics', 'v2').reports().query(**a).execute()
    cols = [h['name'] for h in r.get('columnHeaders', [])]
    return [dict(zip(cols, row)) for row in r.get('rows', [])]


def portee(lang, quiet=False):
    """{video_id: (impressions, ctr %)} summed over all reach reports downloaded so far."""
    from google.auth.transport.requests import AuthorizedSession
    rep = Y.api(lang, 'youtubereporting', 'v1')
    jobs = [j for j in rep.jobs().list().execute().get('jobs', []) if j['reportTypeId'] == REACH]
    if not jobs:
        rep.jobs().create(body={'reportTypeId': REACH, 'name': f'mystudio-{lang}-portee'}).execute()
        print(f'portée : le rapport quotidien vient d\'être demandé à YouTube ({REACH}) ; premiers chiffres sous ~48 h')
        return {}
    reports = rep.jobs().reports().list(jobId=jobs[0]['id']).execute().get('reports', [])
    s, imp, clic = AuthorizedSession(Y.creds(lang)), defaultdict(float), defaultdict(float)
    for r in reports:
        for row in csv.DictReader(io.StringIO(s.get(r['downloadUrl']).text)):
            i = float(row.get('video_thumbnail_impressions') or 0)
            imp[row['video_id']] += i; clic[row['video_id']] += i * float(row.get('video_thumbnail_impressions_ctr') or 0)
    if not reports and not quiet: print('portée : rapport demandé, pas encore rempli par YouTube (~48 h)')
    # shortcut: assumes the ctr column is a ratio (0.05) or a percent (5): shown as given ×100 if ≤ 1; check on the first real report
    return {v: (imp[v], (clic[v] / imp[v]) * (100 if clic[v] / imp[v] <= 1 else 1) if imp[v] else 0) for v in imp}


def trouve_id(lang, x):
    for f in (Path.home() / 'MyStudio' / DOSSIER[lang] / lang / 'episodes').glob('*/09-export/publication.json'):
        for v in json.loads(f.read_text())['videos']:
            if v['nom'] == x and v.get('id'): return v['id']
    if len(x) == 11: return x
    Y.die(f'{x} : ni un identifiant YouTube, ni une vidéo envoyée par outils/youtube.py')


def video(lang, x):
    vid = trouve_id(lang, x)
    it = Y.api(lang).videos().list(part='snippet,contentDetails,statistics', id=vid).execute()['items']
    if not it: Y.die(f'{vid} introuvable sur la chaîne {lang}')
    sn, start, f = it[0]['snippet'], it[0]['snippet']['publishedAt'][:10], f'video=={vid}'
    D = {'id': vid, 'titre': sn['title'], 'publiee': start, 'duree': it[0]['contentDetails']['duration'], 'compteurs': it[0]['statistics']}
    D['totaux'] = q(lang, start, 'views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained,subscribersLost', filters=f)
    D['age_sexe'] = q(lang, start, 'viewerPercentage', 'ageGroup,gender', f, 'gender,ageGroup')
    D['pays'] = q(lang, start, 'views,estimatedMinutesWatched,averageViewPercentage', 'country', f, '-views', 15)
    D['sources'] = q(lang, start, 'views,estimatedMinutesWatched', 'insightTrafficSourceType', f, '-views')
    D['appareils'] = q(lang, start, 'views,estimatedMinutesWatched', 'deviceType', f, '-views')
    D['retention'] = q(lang, start, 'audienceWatchRatio,relativeRetentionPerformance', 'elapsedVideoTimeRatio', f)
    D['jours'] = q(lang, start, 'views,averageViewPercentage', 'day', f, 'day')
    D['portee'] = portee(lang, quiet=True).get(vid)
    t = D['totaux'][0] if D['totaux'] else {}
    print(f'{sn["title"]}  (https://youtu.be/{vid}, publiée le {start})')
    print(f'  vues {t.get("views", 0):.0f} · regardée en moyenne {t.get("averageViewDuration", 0):.0f} s ({t.get("averageViewPercentage", 0):.0f} %) · '
          f'{t.get("estimatedMinutesWatched", 0):.0f} min au total · j\'aime {t.get("likes", 0):.0f} · commentaires {t.get("comments", 0):.0f} · '
          f'partages {t.get("shares", 0):.0f} · abonnés +{t.get("subscribersGained", 0):.0f} −{t.get("subscribersLost", 0):.0f}')
    print(f'  impressions {D["portee"][0]:.0f} · taux de clic {D["portee"][1]:.1f} %' if D['portee'] else '  impressions / taux de clic : pas encore dans les rapports (outils/youtube_stats.py portee)')
    print('  âge × sexe (% des vues) : ' + (', '.join(f'{r["gender"][0]} {r["ageGroup"][3:]} {r["viewerPercentage"]:.0f}%' for r in D['age_sexe'] if r['viewerPercentage'] >= 1) or 'masqué par YouTube (trop peu de vues)'))
    print('  pays : ' + (', '.join(f'{r["country"]} {r["views"]:.0f}' for r in D['pays']) or '—'))
    print('  d\'où viennent les vues : ' + (', '.join(f'{r["insightTrafficSourceType"]} {r["views"]:.0f}' for r in D['sources']) or '—'))
    print('  appareils : ' + (', '.join(f'{r["deviceType"]} {r["views"]:.0f}' for r in D['appareils']) or '—'))
    if D['retention']:
        R = D['retention']; pts = [R[0]] + [r for r in R if any(abs(r['elapsedVideoTimeRatio'] - k) < .006 for k in (.05, .1, .25, .5, .75, .95))]
        print('  rétention (part de la vidéo → part des spectateurs encore là) : ' + ', '.join(f'{r["elapsedVideoTimeRatio"]:.0%} → {r["audienceWatchRatio"]:.0%}' for r in pts))
        chute = max(range(1, len(R)), key=lambda i: R[i - 1]['audienceWatchRatio'] - R[i]['audienceWatchRatio'])
        print(f'  plus grosse chute : vers {R[chute]["elapsedVideoTimeRatio"]:.0%} de la vidéo ({R[chute - 1]["audienceWatchRatio"]:.0%} → {R[chute]["audienceWatchRatio"]:.0%})')
    garde(lang, vid, D)


def chaine(lang, depuis):
    rows = q(lang, depuis, 'views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,subscribersGained', 'video', None, '-views', 200)
    ids = [r['video'] for r in rows]; titres, P = {}, portee(lang, quiet=True)
    for i in range(0, len(ids), 50):
        for it in Y.api(lang).videos().list(part='snippet,contentDetails', id=','.join(ids[i:i + 50])).execute().get('items', []):
            titres[it['id']] = (it['snippet']['title'], it['snippet']['publishedAt'][:10], it['contentDetails']['duration'])
    print(f'Chaîne {lang.upper()} depuis {depuis} : {len(rows)} vidéos, {sum(r["views"] for r in rows):.0f} vues')
    print(f'  {"vues":>6} {"moy.":>5} {"%vu":>4} {"abo":>4} {"impr.":>6} {"clic":>5}  publiée    durée     titre')
    for r in rows:
        t, p = titres.get(r['video'], ('?', '?', '?')), P.get(r['video'])
        r.update(titre=t[0], publiee=t[1], duree=t[2], impressions=p[0] if p else None, ctr=p[1] if p else None)
        print(f'  {r["views"]:>6.0f} {r["averageViewDuration"]:>4.0f}s {r["averageViewPercentage"]:>3.0f}% {r["subscribersGained"]:>4.0f} '
              f'{(f"{p[0]:.0f}" if p else "—"):>6} {(f"{p[1]:.1f}%" if p else "—"):>5}  {t[1]} {t[2]:<9} {t[0][:60]}')
    garde(lang, 'chaine', rows)


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[1] not in Y.CHAINES: print(__doc__); return
    cmd, lang = a[0], a[1]
    if cmd == 'video' and len(a) > 2: video(lang, a[2])
    elif cmd == 'chaine': chaine(lang, a[a.index('--depuis') + 1] if '--depuis' in a else '2026-10-01')
    elif cmd == 'portee':
        P = portee(lang); garde(lang, 'portee', P)
        for v, (i, c) in sorted(P.items(), key=lambda x: -x[1][0]): print(f'  {v}  {i:>7.0f} impressions  {c:>5.1f} % de clics')
    else: print(__doc__)


if __name__ == '__main__':
    main()
