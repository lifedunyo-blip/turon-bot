"""Yangilikda rasm yoki video bo'lmasa, mavzuga mos erkin litsenziyali rasm topadi (Wikimedia Commons).

Muallif va litsenziya ko'rsatiladi (CC BY / CC BY-SA talabi), shuning uchun faqat erkin rasmlar olinadi.
"""
import html, json, os, re, urllib.parse, urllib.request

UA = {'User-Agent': 'TuronNewsBot/1.0 (https://github.com/lifedunyo-blip/turon-bot)'}
API = 'https://commons.wikimedia.org/w/api.php'
_OK_LIC = re.compile(r'^(public domain|pd|cc0|cc by(-sa)? [0-9.]+|cc by(-sa)?)', re.I)
_BAD = re.compile(r'impersonat|illustrat|caricatur|cartoon|drawing|meme|logo|signature|coat of arms|map|diagram|chart|'
                  r'graffiti|mural|statue|wax|poster|stamp|coin|banknote|screenshot|svg|tomb|grave|funeral|nude|nsfw', re.I)

PROMPT = """News headline (Uzbek/Russian/English): %s
Short text: %s

Give up to 3 short English search queries for Wikimedia Commons to find a REAL photo that illustrates this news.
Order: 1) the main person's full name (e.g. "Volodymyr Zelensky"), 2) the main place or landmark (e.g. "Kremlin Moscow"),
3) the main object (e.g. "MQ-9 Reaper drone"). Do not use generic words alone. Return ONLY a JSON array of strings."""


def _ai_queries(title, summary, key, model):
    body = json.dumps({'model': model, 'max_tokens': 200,
                       'messages': [{'role': 'user', 'content': PROMPT % (title[:300], (summary or '')[:600])}]}).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body,
                                 headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    with urllib.request.urlopen(req, timeout=40) as r:
        out = json.loads(r.read())
    text = ''.join(p.get('text', '') for p in out.get('content', []))
    q = json.loads(text[text.index('['):text.rindex(']') + 1])
    return [s.strip() for s in q if isinstance(s, str) and 2 < len(s.strip()) < 80][:3]


def _search(q):
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': '6', 'gsrlimit': '15',
              'gsrsearch': q + ' filetype:bitmap', 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '1280'}
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(params), headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
    pages = sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    for p in pages:
        ii = (p.get('imageinfo') or [{}])[0]
        meta = ii.get('extmetadata') or {}
        lic = (meta.get('LicenseShortName') or {}).get('value', '')
        name = p.get('title', '')
        if ii.get('mime') not in ('image/jpeg', 'image/png') or ii.get('width', 0) < 800 or ii.get('height', 0) < 500:
            continue
        if not _OK_LIC.match(lic.strip()) or _BAD.search(name):
            continue
        if '-nc' in lic.lower() or '-nd' in lic.lower():
            continue
        artist = html.unescape(re.sub(r'<[^>]+>', '', (meta.get('Artist') or {}).get('value', ''))).strip()
        artist = re.sub(r'\s+', ' ', artist)[:60] or 'Wikimedia Commons'
        return {'url': ii.get('thumburl') or ii.get('url'), 'credit': f'{artist}, {lic} / Wikimedia Commons', 'name': name}
    return None


def find(title, summary='', key=None, model=None, log=print):
    """Mavzuga mos rasm: {'url', 'credit'} yoki None."""
    key = key or os.environ.get('ANTHROPIC_API_KEY', '').strip()
    if not key:
        return None
    try:
        qs = _ai_queries(title, summary, key, model or 'claude-haiku-5-5')
    except Exception as e:
        log(f'  Rasm qidiruvi: so\'rov bo\'lmadi ({e})')
        return None
    for q in qs:
        try:
            r = _search(q)
            if r:
                log(f'  Mavzuga mos rasm topildi: {r["name"]} ({q})')
                return r
        except Exception as e:
            log(f'  Rasm qidiruvi xato ({q}: {e})')
    return None
