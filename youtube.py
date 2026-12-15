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


def upload(mp4, title, description, shorts=True, thumb=None):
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
            vid = json.loads(r.read()).get('id')
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        raise RuntimeError(f'YouTube yuklamadi ({e.code}) {msg[:200]}')
    if vid and thumb:
        try:
            set_thumbnail(vid, thumb)
            print('  YouTube muqova qo\'yildi', flush=True)
        except Exception as e:
            print(f'  YouTube muqova: {e}', flush=True)
    return vid

# ---------- muqova (obloshka): odamni qiziqtiradigan katta sarlavha + yangilik rasmi ----------
def _wrapw(d, text, f, maxw):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if cur and d.textlength(t, font=f) > maxw:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def thumbnail(img_data, text, label='', vertical=False):
    """YouTube muqovasi: 1280x720 (katta video) yoki 720x1280 (Shorts) JPEG."""
    import io
    from PIL import Image, ImageDraw, ImageEnhance
    import voice
    W, H = (720, 1280) if vertical else (1280, 720)
    src = None
    if img_data:
        try:
            src = Image.open(io.BytesIO(img_data)).convert('RGB')
        except Exception:
            src = None
    if src is None:
        im = Image.new('RGB', (W, H), (12, 20, 56))
    else:
        s = max(W / src.width, H / src.height)
        src = src.resize((int(src.width * s) + 1, int(src.height * s) + 1), Image.LANCZOS)
        x, y = (src.width - W) // 2, max(0, (src.height - H) // 3)
        im = src.crop((x, y, x + W, y + H))
        im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.15)).enhance(1.2)
    # pastki qismni qoraytirish: yozuv aniq o'qilsin
    g0 = int(H * (0.4 if vertical else 0.3))
    grad = Image.new('L', (1, H))
    for yy in range(H):
        grad.putpixel((0, yy), 0 if yy < g0 else min(225, int(225 * ((yy - g0) / (H - g0)) ** 0.8)))
    im = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), im, grad.resize((W, H)))
    d = ImageDraw.Draw(im)
    text = _lat(_clean(text)).upper().rstrip('.')
    pad = 44
    maxh = int(H * (0.34 if vertical else 0.5))
    size = 92 if vertical else 100
    while True:
        f = voice._font(size)
        lines = _wrapw(d, text, f, W - 2 * pad)
        if (len(lines) <= 4 and len(lines) * size * 1.1 <= maxh) or size <= 40:
            break
        size -= 4
    lines = lines[:4]
    lh = int(size * 1.1)
    y = H - pad - len(lines) * lh - (170 if vertical else 0)
    for i, ln in enumerate(lines):
        d.text((pad, y), ln, font=f, fill=(255, 214, 0) if i == 0 else (255, 255, 255),
               stroke_width=max(3, size // 12), stroke_fill=(0, 0, 0))
        y += lh
    # yuqorida: TURON belgisi va bo'lim (SIYOSAT / URUSH / TEZKOR)
    bf = voice._font(40)
    bw = d.textlength('TURON', font=bf)
    d.rounded_rectangle([pad - 10, pad - 10, pad + bw + 22, pad + 50], 10, fill=(200, 16, 46))
    d.text((pad + 6, pad + 20), 'TURON', font=bf, fill=(255, 255, 255), anchor='lm')
    if label:
        lab = _lat(_clean(label)).lstrip('#').replace('_', ' ').upper()
        lf = voice._font(30)
        lx = pad + bw + 40
        lw = d.textlength(lab, font=lf)
        d.rounded_rectangle([lx, pad - 4, lx + lw + 32, pad + 44], 10, fill=(255, 214, 0))
        d.text((lx + 16, pad + 20), lab, font=lf, fill=(0, 0, 0), anchor='lm')
    d.rectangle([0, 0, W - 1, H - 1], outline=(200, 16, 46), width=10)
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=88)
    return out.getvalue()


def thumb_safe(img, text, label='', vertical=False):
    """Muqova tayyorlashda xato bo'lsa — None (video baribir yuklanadi). img: bayt yoki baytni qaytaradigan funksiya."""
    try:
        return thumbnail(img() if callable(img) else img, text, label, vertical)
    except Exception as e:
        print(f'  YouTube muqova tayyorlanmadi ({e})', flush=True)
        return None


def set_thumbnail(vid, jpg):
    tok = _token()
    req = urllib.request.Request(
        f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}&uploadType=media',
        data=jpg, method='POST', headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'image/jpeg'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            r.read()
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        raise RuntimeError(f'muqova qo\'yilmadi ({e.code}) {msg[:200]}')
