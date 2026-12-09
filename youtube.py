"""YouTube Shorts'ga avtomatik yuklash (Sardor ovozli videolar).

Kerakli GitHub Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Kalitlar hech qachon logga yozilmaydi.
Kalitlar qo'yildi: 2026-12-08
"""
import json, os, re, urllib.request, urllib.parse

TAGS = ['янгиликлар', 'дунё', 'сиёсат', 'ўзбекистон', 'turon_new', 'yangiliklar', 'shorts']


PAUSED = False  # Fursat Media (kun Yangiliklari brend hisobi) ga ulandi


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


def _lat(s):
    """YouTube uchun lotin yozuvi (o'zbek auditoriyasi)."""
    import voice
    s = re.sub(r'(?<=[аеёиоуўэюяАЕЁИОУЎЭЮЯ])ц', 'тс', s)
    s = re.sub(r'(?<=[аеёиоуўэюяАЕЁИОУЎЭЮЯ])Ц', 'ТС', s)
    s = voice.to_latin(s)
    return re.sub(r'(\d) ming ta\b', r'\1 mingta', s)


def upload(mp4, title, description, shorts=True):
    tok = _token()
    title = _lat(_clean(title))
    if len(title) > 90:
        title = title[:88].rsplit(' ', 1)[0] + '…'
    if shorts:
        title += ' #shorts'
    desc = _lat(_clean(description))[:4500]
    meta = {'snippet': {'title': title, 'description': desc, 'tags': TAGS if shorts else [t for t in TAGS if t != 'shorts'], 'categoryId': '25',
                        'defaultLanguage': 'uz', 'defaultAudioLanguage': 'uz'},
            'status': {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': False}}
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
