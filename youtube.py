"""YouTube Shorts'ga avtomatik yuklash (Sardor ovozli videolar).

Kerakli GitHub Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Kalitlar hech qachon logga yozilmaydi.
Kalitlar qo'yildi: 2026-12-08
"""
import json, os, re, urllib.request, urllib.parse

TAGS = ['янгиликлар', 'дунё', 'сиёсат', 'ўзбекистон', 'turon_new', 'yangiliklar', 'shorts']


PAUSED = True  # Vaqtincha: kalit boshqa kanalga ulangan, Fursat Media'ga qayta ulanguncha


def enabled():
    return not PAUSED and all(os.environ.get(k) for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'))


def _token():
    data = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()
    try:
        with urllib.request.urlopen('https://oauth2.googleapis.com/token', data, timeout=30) as r:
            return json.loads(r.read())['access_token']
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'YouTube kaliti ishlamadi ({e.code})')


def _clean(s):
    s = re.sub(r'<[^>]+>', '', s or '')
    return re.sub(r'[<>]', '', s).strip()


def upload(mp4, title, description):
    tok = _token()
    title = _clean(title)
    if len(title) > 90:
        title = title[:88].rsplit(' ', 1)[0] + '…'
    title += ' #shorts'
    desc = _clean(description)[:4500]
    meta = {'snippet': {'title': title, 'description': desc, 'tags': TAGS, 'categoryId': '25',
                        'defaultLanguage': 'uz', 'defaultAudioLanguage': 'uz'},
            'status': {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}
    req = urllib.request.Request(
        'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
        data=json.dumps(meta).encode(), method='POST',
        headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json; charset=UTF-8',
                 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(len(mp4))})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            loc = r.headers['Location']
        req = urllib.request.Request(loc, data=mp4, method='PUT', headers={'Content-Type': 'video/mp4'})
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read()).get('id')
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        raise RuntimeError(f'YouTube yuklamadi ({e.code}) {msg[:200]}')
