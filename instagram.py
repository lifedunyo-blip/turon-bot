"""Instagram'ga avtomatik joylash: o'zimizning TURON kartochkasi + matn.

Kerakli muhit o'zgaruvchilari (GitHub Secrets):
  IG_PAGE_TOKEN  - Facebook sahifasi tokeni (muddatsiz)
  GITHUB_TOKEN   - rasmni vaqtincha ochiq joyga (GitHub Release) yuklash uchun
  GITHUB_REPOSITORY - avtomatik beriladi (owner/repo)
Token hech qachon logga yozilmaydi.
"""
import io, json, os, re, time, html, textwrap
import urllib.request, urllib.parse, urllib.error
from PIL import Image, ImageDraw
import cards as C

GRAPH = 'https://graph.facebook.com/v25.0'
TAG = 'ig-media'
KEEP = 15
_ig_id = None


def enabled():
    return bool(os.environ.get('IG_PAGE_TOKEN')) and bool(os.environ.get('GITHUB_TOKEN'))


# ---------- HTTP ----------
def _req(url, data=None, headers=None, method=None):
    h = dict(headers or {})
    body = None
    if data is not None:
        if isinstance(data, (bytes, bytearray)):
            body = bytes(data)
        else:
            body = urllib.parse.urlencode(data).encode()
            h.setdefault('Content-Type', 'application/x-www-form-urlencoded')
    r = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        msg = e.read().decode('utf-8', 'ignore')[:300]
        raise RuntimeError(f'HTTP {e.code}: {msg}') from None


def _fb(path, data=None, method=None):
    tok = os.environ['IG_PAGE_TOKEN']
    return _req(GRAPH + path, data, {'Authorization': 'Bearer ' + tok}, method)


def _gh(url, data=None, method=None, ctype=None):
    h = {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
         'Accept': 'application/vnd.github+json', 'User-Agent': 'turon-bot'}
    if ctype:
        h['Content-Type'] = ctype
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        h['Content-Type'] = 'application/json'
    return _req(url, data, h, method)


# ---------- Rasmni ochiq joyga yuklash (GitHub Release asset) ----------
def _release():
    repo = os.environ.get('GITHUB_REPOSITORY', 'lifedunyo-blip/turon-bot')
    base = f'https://api.github.com/repos/{repo}'
    try:
        return base, _gh(f'{base}/releases/tags/{TAG}')
    except RuntimeError as e:
        if '404' not in str(e):
            raise
    rel = _gh(f'{base}/releases', {'tag_name': TAG, 'name': 'Instagram media (avtomatik)',
                                   'body': "Instagram uchun vaqtinchalik rasmlar. Eskilari o'chiriladi.",
                                   'prerelease': True}, 'POST')
    return base, rel


def upload_image(jpg):
    base, rel = _release()
    # eski rasmlarni tozalash
    assets = sorted(_gh(f"{base}/releases/{rel['id']}/assets?per_page=100"), key=lambda a: a['created_at'])
    for a in assets[:-KEEP]:
        try:
            _gh(f"{base}/releases/assets/{a['id']}", method='DELETE')
        except Exception:
            pass
    name = f'turon_{int(time.time())}.jpg'
    up = rel['upload_url'].split('{')[0] + '?name=' + name
    a = _gh(up, jpg, 'POST', 'image/jpeg')
    return a['browser_download_url']


# ---------- Kartochka ----------
def _clean(s):
    s = re.sub(r'[^\u0000-\uffff]', '', s or '')
    s = re.sub(r'[\u2600-\u27bf\ufe0f\u200d]', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def _wrap(d, text, font, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def news_card(title, summary, source, label):
    W, H = 1080, 1350
    img, d = C._canvas(W, H)
    # yuqori qism
    d.text((64, 60), 'TURON', font=C.BOLD(64), fill=C.GOLD)
    tm = time.gmtime(time.time() + 5 * 3600)
    date = f'{tm.tm_mday}-{C.MONTHS[tm.tm_mon - 1].lower()}, {tm.tm_year}'
    d.text((W - 64, 92), date, font=C.BOLD(28), fill=C.WHITE, anchor='ra')
    lf = C.BOLD(30)
    lw = d.textlength(label, font=lf)
    red = label.startswith('#')
    d.rounded_rectangle([64, 200, 64 + lw + 48, 256], 28, fill=(200, 30, 45) if red else C.GOLD)
    d.text((88, 228), label, font=lf, fill=C.WHITE if red else (20, 28, 60), anchor='lm')
    # sarlavha (avtomatik o'lcham)
    title = _clean(title)
    box_w, top, max_h = W - 128, 300, 560
    size = 76
    while size > 40:
        f = C.BOLD(size)
        lines = _wrap(d, title, f, box_w)
        if len(lines) * size * 1.22 <= max_h:
            break
        size -= 4
    lines = lines[:8]
    y = top
    for ln in lines:
        d.text((64, y), ln, font=f, fill=C.WHITE)
        y += size * 1.22
    # qisqa mazmun
    y += 30
    d.line([(64, y), (220, y)], fill=C.GOLD, width=5)
    y += 34
    sf = C.REG(34)
    summ = _clean(re.sub(r'<[^>]+>', ' ', summary or ''))
    slines = _wrap(d, summ, sf, box_w)
    avail = int((H - 190 - y) // 48)
    if avail > 0 and slines:
        if len(slines) > avail:
            slines = slines[:avail]
            slines[-1] = slines[-1].rstrip(' .,;:') + '…'
        for ln in slines:
            d.text((64, y), ln, font=sf, fill=(215, 222, 240))
            y += 48
    # pastki qism
    C._footer(d, W, H - 130, ('Манба: ' + _clean(source))[:44] if source else 'Telegram: t.me/turon_new')
    return C._out(img)


# ---------- Matn ----------
HASHTAGS = '#янгиликлар #дунё #сиёсат #ўзбекистон #turon_new #yangiliklar'


def caption_from(text, question=None):
    t = re.sub(r'<br\s*/?>', '\n', text or '')
    t = re.sub(r'<[^>]+>', '', t)
    t = html.unescape(t)
    t = re.sub(r'👆 ?@turon_new\s*(.*)', r'\1\n📲 Telegram: t.me/turon_new', t)
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    extra = ''
    if question:
        extra += f'\n\n💬 {question.strip()} Фикрингизни изоҳда ёзинг 👇'
    extra += '\n➕ Обуна бўлинг — энг муҳим янгиликлар ҳар куни: @turon_new'
    k = t.find('📲 Telegram')
    t = (t[:k].rstrip() + extra + '\n' + t[k:]) if k > 0 else t + extra
    tail = '\n\n' + HASHTAGS
    if len(t) + len(tail) > 2150:
        t = t[:2150 - len(tail)].rsplit(' ', 1)[0] + '…'
    import voice  # Instagram matni lotin yozuvida (17.12); Telegram kirillda qoladi
    return voice.to_latin(t + tail)


# ---------- Joylash ----------
def _ig():
    global _ig_id
    if not _ig_id:
        r = _fb('/me?fields=instagram_business_account')
        _ig_id = (r.get('instagram_business_account') or {}).get('id')
        if not _ig_id:
            raise RuntimeError('Sahifaga Instagram ulanmagan')
    return _ig_id


def post(title, summary, source, text, breaking=False, war=False):
    label = '#ТЕЗКОР_ХАБАР' if breaking else ('УРУШ' if war else 'СИЁСАТ')
    jpg = news_card(title, summary, source, label)
    url = upload_image(jpg)
    ig = _ig()
    c = _fb(f'/{ig}/media', {'image_url': url, 'caption': caption_from(text)}, 'POST')
    cid = c['id']
    for _ in range(20):
        st = _fb(f'/{cid}?fields=status_code').get('status_code')
        if st == 'FINISHED':
            break
        if st == 'ERROR':
            raise RuntimeError('Instagram rasmni qabul qilmadi')
        time.sleep(3)
    r = _fb(f'/{ig}/media_publish', {'creation_id': cid}, 'POST')
    return r.get('id')


# ---------- Istoriya (Stories) ----------
def story_card(title, label):
    W, H = 1080, 1920
    img, d = C._canvas(W, H)
    d.text((W // 2, 230), 'TURON', font=C.BOLD(96), fill=C.GOLD, anchor='mm')
    lf = C.BOLD(40)
    lw = d.textlength(label, font=lf)
    red = label.startswith('#')
    d.rounded_rectangle([W // 2 - lw / 2 - 36, 420, W // 2 + lw / 2 + 36, 496], 38, fill=(200, 30, 45) if red else C.GOLD)
    d.text((W // 2, 458), label, font=lf, fill=C.WHITE if red else (20, 28, 60), anchor='mm')
    title = _clean(title)
    size = 92
    while size > 48:
        f = C.BOLD(size)
        lines = _wrap(d, title, f, W - 140)
        if len(lines) * size * 1.22 <= 900:
            break
        size -= 4
    lines = lines[:9]
    y = 600 + (900 - len(lines) * size * 1.22) / 2
    for ln in lines:
        d.text((W // 2, y), ln, font=f, fill=C.WHITE, anchor='ma')
        y += size * 1.22
    d.rounded_rectangle([140, H - 300, W - 140, H - 190], 55, fill=(22, 32, 80), outline=C.GOLD, width=3)
    d.text((W // 2, H - 245), 'Батафсил: Telegram @turon_new', font=C.BOLD(36), fill=C.GOLD, anchor='mm')
    return C._out(img)


def digest_story_card(head, items):
    W, H = 1080, 1920
    img, d = C._canvas(W, H)
    d.text((W // 2, 200), 'TURON', font=C.BOLD(90), fill=C.GOLD, anchor='mm')
    head = _clean(head)
    hf = C.BOLD(44)
    hl = _wrap(d, head, hf, W - 160)
    y = 300
    for ln in hl[:2]:
        d.text((W // 2, y), ln, font=hf, fill=C.WHITE, anchor='ma')
        y += 58
    y += 40
    rows = [_clean(x) for x in items][:5]
    size = 52
    while size > 28:
        f = C.REG(size)
        need = sum(len(_wrap(d, r, f, W - 230)) for r in rows) * size * 1.25 + len(rows) * 50
        if need <= H - 330 - y:
            break
        size -= 2
    for i, r in enumerate(rows):
        d.ellipse([70, y, 130, y + 60], fill=C.GOLD)
        d.text((100, y + 30), str(i + 1), font=C.BOLD(34), fill=(20, 28, 60), anchor='mm')
        for ln in _wrap(d, r, f, W - 230):
            d.text((160, y + 8), ln, font=f, fill=C.WHITE)
            y += size * 1.25
        y += 50
    d.rounded_rectangle([140, H - 260, W - 140, H - 160], 50, fill=(22, 32, 80), outline=C.GOLD, width=3)
    d.text((W // 2, H - 210), 'Telegram: @turon_new', font=C.BOLD(36), fill=C.GOLD, anchor='mm')
    return C._out(img)


def post_story(jpg):
    url = upload_image(jpg)
    ig = _ig()
    c = _fb(f'/{ig}/media', {'image_url': url, 'media_type': 'STORIES'}, 'POST')
    cid = c['id']
    for _ in range(20):
        st = _fb(f'/{cid}?fields=status_code').get('status_code')
        if st == 'FINISHED':
            break
        if st == 'ERROR':
            raise RuntimeError('Instagram istoriyani qabul qilmadi')
        time.sleep(3)
    return _fb(f'/{ig}/media_publish', {'creation_id': cid}, 'POST').get('id')


# ---------- Musiqa (o'zimiz yaratgan, mualliflik huquqisiz) ----------
MOODS = {
    'war': ['cinematic tension', 'dramatic', 'war'],
    'politics': ['news', 'documentary', 'serious'],
    'breaking': ['breaking news', 'urgent', 'pulse'],
    'digest': ['ambient', 'calm piano', 'reflective'],
}
_CHORDS = {
    'war': [(55.0, 65.4, 82.4), (49.0, 58.3, 73.4)],
    'politics': [(110.0, 130.8, 164.8), (98.0, 123.5, 146.8), (87.3, 110.0, 130.8), (98.0, 123.5, 146.8)],
    'breaking': [(110.0, 130.8, 164.8), (116.5, 138.6, 174.6)],
    'digest': [(130.8, 164.8, 196.0), (110.0, 130.8, 164.8), (87.3, 110.0, 130.8), (98.0, 123.5, 146.8)],
}


def synth_music(mood, seconds=10, sr=44100):
    """Kechagi silliq fon ohangi (taq-taqsiz), telefonda eshitilishi uchun bir oktava yuqori va balandroq."""
    import math, struct, wave
    chords = _CHORDS.get(mood, _CHORDS['politics'])
    oct_up = 4 if max(max(c) for c in chords) < 100 else 2
    n = int(seconds * sr)
    seg = n / len(chords)
    xf = 0.6 * sr
    buf = [0.0] * n
    for i in range(n):
        tt = i / sr
        idx = min(int(i // seg), len(chords) - 1)
        left = (idx + 1) * seg - i
        mix = 0.0 if idx == len(chords) - 1 or left > xf else 1 - left / xf
        v = 0.0
        for c, w in ((chords[idx], 1 - mix), (chords[min(idx + 1, len(chords) - 1)], mix)):
            if w <= 0:
                continue
            for k, f in enumerate(c):
                f *= oct_up
                v += w * math.sin(2 * math.pi * f * tt) * (0.30 - 0.06 * k)
                v += w * math.sin(2 * math.pi * f * 2.003 * tt) * 0.04
        v *= 0.85 + 0.15 * math.sin(2 * math.pi * 0.25 * tt)
        buf[i] = v * min(1.0, tt / 1.2, (seconds - tt) / 1.8)
    peak = max(abs(x) for x in buf) or 1.0
    g = 0.38 / peak  # ovoz balandligi (1.0 = eng baland)
    out = struct.pack('<%dh' % n, *(int(x * g * 32767) for x in buf))
    b = io.BytesIO()
    with wave.open(b, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(out)
    return b.getvalue()


# Tayyor musiqalar (Pixabay litsenziyasi: bepul, muallif ko'rsatilmaydi) + foydalanuvchining "Urush rekviyemi"
_PX = 'https://cdn.pixabay.com/download/audio/'
_WAR_TRACKS = [
    {'url': _PX + '2023/09/24/audio_830474a472.mp3', 'start': 68},   # Requiem (alban_gogh)
    {'url': _PX + '2023/09/05/audio_39fe0ca158.mp3', 'start': 17},   # Requiem, xor bilan
    {'url': _PX + '2026/01/29/audio_5b3ab8c18c.mp3', 'start': 87},   # After war soundtrack
    {'url': _PX + '2024/10/23/audio_9f9a721527.mp3', 'start': 69},   # Sad strings
    {'url': _PX + '2025/04/02/audio_af2e460346.mp3', 'start': 1},    # The Last Post
]
# Foydalanuvchi tanlovi: faqat music/ papkasidagi o'z musiqasi ("Urush rekviyemi") - barcha istoriyalarga
_CHOSEN = []
MUSIC_TRACKS = {'war': _CHOSEN, 'breaking': _CHOSEN, 'politics': _CHOSEN, 'digest': _CHOSEN}
_track_i = {}


def _track_audio(mood, seconds, out):
    """Mavzuga mos tayyor musiqadan bo'lak kesadi (navbatma-navbat). Bo'lmasa False."""
    import subprocess, base64, random
    lst = MUSIC_TRACKS.get(mood)
    if lst is None:
        return False
    # music/ papkasiga yuklangan har qanday .mp3 (foydalanuvchining o'z musiqalari) ham qo'shiladi
    md = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'music')
    if os.path.isdir(md):
        lst = [{'file': 'music/' + f, 'start': 0} for f in sorted(os.listdir(md)) if f.lower().endswith(('.mp3', '.m4a', '.wav', '.ogg', '.b64'))] + list(lst)
    if not lst:
        return False
    i0 = _track_i.get(mood, random.randrange(len(lst)))
    for k in range(len(lst)):
        tr = lst[(i0 + k) % len(lst)]
        try:
            if 'file' in tr:
                fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), tr['file'])
                if not os.path.exists(fp):
                    continue
                data = open(fp, 'rb').read()
                if fp.endswith('.b64'):
                    data = base64.b64decode(data)
            else:
                req = urllib.request.Request(tr['url'], headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://pixabay.com/'})
                data = urllib.request.urlopen(req, timeout=60).read()
            src = out + '.src.mp3'
            open(src, 'wb').write(data)
            fo = max(0.5, seconds - 2)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(tr['start']), '-t', str(seconds), '-i', src,
                            '-af', f'loudnorm=I=-22:TP=-3,afade=t=in:d=0.6,afade=t=out:st={fo}:d=2', '-ac', '2', '-ar', '44100', out],
                           check=True, timeout=120)
            _track_i[mood] = (i0 + k + 1) % len(lst)
            return True
        except Exception as e:
            print(f'  Musiqa olinmadi ({tr.get("file") or tr.get("url")}): {e}')
    return False


def make_video(jpg, mood, seconds=9):
    import subprocess, tempfile
    d = tempfile.mkdtemp()
    img, aud, out = d + '/c.jpg', d + '/m.wav', d + '/v.mp4'
    open(img, 'wb').write(jpg)
    if mood in MUSIC_TRACKS and os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'music')):
        seconds = 15
    if not _track_audio(mood, seconds + 1, aud):
        open(aud, 'wb').write(synth_music(mood, seconds + 1))
    # Faqat yuqori qism sekin kattalashadi; pastdagi "Батафсил" tugmasi qimirlamaydi
    vf = ("[0:v]split[a][b];[a]scale=1080:1920,zoompan=z='1+0.00015*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          ":d=1:s=1080x1920:fps=30[z];[b]crop=1080:400:0:1520[f];[z][f]overlay=0:1520,format=yuv420p[v]")
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', '30', '-i', img, '-i', aud,
           '-filter_complex', vf, '-map', '[v]', '-map', '1:a', '-t', str(seconds),
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-c:a', 'aac', '-b:a', '128k',
           '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True, timeout=180)
    return open(out, 'rb').read()


def upload_file(data, ext, ctype):
    base, rel = _release()
    assets = sorted(_gh(f"{base}/releases/{rel['id']}/assets?per_page=100"), key=lambda a: a['created_at'])
    for a in assets[:-KEEP]:
        try:
            _gh(f"{base}/releases/assets/{a['id']}", method='DELETE')
        except Exception:
            pass
    name = f'turon_{int(time.time())}.{ext}'
    up = rel['upload_url'].split('{')[0] + '?name=' + name
    return _gh(up, data, 'POST', ctype)['browser_download_url']


_used_audio = []


def find_audio(mood):
    import random
    ig = _ig()
    qs = list(MOODS.get(mood, MOODS['politics']))
    random.shuffle(qs)
    for q in qs:
        try:
            r = _fb('/ig_audio?' + urllib.parse.urlencode({'audio_type': 'music', 'user_id': ig, 'search_query': q}))
        except Exception:
            continue
        items = [a for a in r.get('audio', r.get('data', [])) if a.get('audio_id')]
        fresh = [a for a in items if a['audio_id'] not in _used_audio] or items
        if fresh:
            a = random.choice(fresh[:8])
            _used_audio.append(a['audio_id'])
            del _used_audio[:-20]
            return a['audio_id']
    return None


def _wait(cid, tries=60, pause=5):
    for _ in range(tries):
        st = _fb(f'/{cid}?fields=status_code').get('status_code')
        if st == 'FINISHED':
            return
        if st == 'ERROR':
            raise RuntimeError('Instagram videoni qabul qilmadi')
        time.sleep(pause)
    raise RuntimeError('Instagram video tayyor bo\'lmadi')


def post_story_video(jpg, mood):
    url = upload_file(make_video(jpg, mood), 'mp4', 'video/mp4')
    ig = _ig()
    cid = _fb(f'/{ig}/media', {'video_url': url, 'media_type': 'STORIES'}, 'POST')['id']
    _wait(cid)
    return _fb(f'/{ig}/media_publish', {'creation_id': cid}, 'POST').get('id')


def post_reel(jpg, caption_text, mood):
    url = upload_file(make_video(jpg, mood), 'mp4', 'video/mp4')
    ig = _ig()
    data = {'video_url': url, 'media_type': 'REELS', 'caption': caption_from(caption_text), 'share_to_feed': 'true'}
    aid = None
    try:
        aid = find_audio(mood)
    except Exception:
        aid = None
    if aid:
        data['audio_configuration'] = json.dumps({'audio_id': aid, 'audio_volume': 90, 'video_volume': 1})
    try:
        cid = _fb(f'/{ig}/media', data, 'POST')['id']
    except RuntimeError:
        if not aid:
            raise
        data.pop('audio_configuration')
        cid = _fb(f'/{ig}/media', data, 'POST')['id']
    _wait(cid)
    return _fb(f'/{ig}/media_publish', {'creation_id': cid}, 'POST').get('id')


# ---------- Asl media (yangilikning o'z rasmi / videosi) ----------
def _open_img(data):
    im = Image.open(io.BytesIO(data))
    im.load()
    return im.convert('RGB')


def _blur_fill(im, W, H):
    from PIL import ImageFilter, ImageEnhance
    r = max(W / im.width, H / im.height)
    bg = im.resize((max(W, int(im.width * r) + 1), max(H, int(im.height * r) + 1)))
    l, t = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(40))
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    r = min(W / im.width, H / im.height)
    fg = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    return bg


def _photo_card(data, title, label, H, ph, story):
    """Yangilikning asl rasmi ustiga sarlavha yozilgan kartochka (UzVideo uslubida)."""
    W = 1080
    src = _open_img(data)
    # Rasm to'liq ramkaga sig'adi (chetlari kesilmaydi); bo'sh joy shu rasmning xira nusxasi bilan to'ldiriladi
    from PIL import ImageFilter, ImageEnhance
    r = max(W / src.width, ph / src.height)
    im = src.resize((max(W, int(src.width * r) + 1), max(ph, int(src.height * r) + 1)))
    l, t = (im.width - W) // 2, (im.height - ph) // 2
    im = ImageEnhance.Brightness(im.crop((l, t, l + W, t + ph)).filter(ImageFilter.GaussianBlur(40))).enhance(0.55)
    r = min(W / src.width, (ph - 170) / src.height)
    fg = src.resize((int(src.width * r), int(src.height * r)), Image.LANCZOS)
    fy = max(170, min(ph - fg.height, int(ph * 0.42 - fg.height / 2)))
    im.paste(fg, ((W - fg.width) // 2, fy))
    img, d = C._canvas(W, H)
    img.paste(im, (0, 0))
    # rasm pastini to'q fonga silliq o'tkazish
    grad = Image.new('L', (1, H))
    g0 = max(int(ph * 0.45), fy + fg.height - 160)
    g0 = min(g0, ph - 120)
    for y in range(H):
        grad.putpixel((0, y), 0 if y < g0 else min(255, int(255 * ((y - g0) / (ph - g0)) ** 1.3)) if y < ph else 255)
    dark = Image.new('RGB', (W, H), (12, 20, 56))
    img = Image.composite(dark, img, grad.resize((W, H)))
    # tepa: yuqori qismda ham yengil soya (logotip o'qilishi uchun)
    top = Image.new('L', (1, 220))
    for y in range(220):
        top.putpixel((0, y), int(150 * (1 - y / 220)))
    img.paste((0, 0, 0), (0, 0, W, 220), top.resize((W, 220)))
    d = ImageDraw.Draw(img)
    s = 1.25 if story else 1.0
    d.text((56, 48), 'TURON', font=C.BOLD(int(60 * s)), fill=C.GOLD)
    tm = time.gmtime(time.time() + 5 * 3600)
    d.text((W - 56, int(70 * s)), f'{tm.tm_mday}-{C.MONTHS[tm.tm_mon - 1].lower()}, {tm.tm_year}',
           font=C.BOLD(int(28 * s)), fill=C.WHITE, anchor='ra')
    # sarlavha pastdan yuqoriga joylashadi
    title = _clean(title)
    bottom = H - (440 if story else 140)  # istoriyada pastki 400px qimirlamaydi
    max_h = (600 if story else 430)
    size = int(70 * s)
    while size > 40:
        f = C.BOLD(size)
        lines = _wrap(d, title, f, W - 120)
        if len(lines) * size * 1.2 <= max_h:
            break
        size -= 3
    lines = lines[:8]
    lh = size * 1.2
    y = bottom - len(lines) * lh
    lf = C.BOLD(int(30 * s))
    lw = d.textlength(label, font=lf)
    red = label.startswith('#')
    ly = y - int(80 * s)
    d.rounded_rectangle([60, ly, 60 + lw + 48, ly + int(56 * s)], int(28 * s), fill=(200, 30, 45) if red else C.GOLD)
    d.text((84, ly + int(28 * s)), label, font=lf, fill=C.WHITE if red else (20, 28, 60), anchor='lm')
    for ln in lines:
        d.text((61, y + 3), ln, font=f, fill=(0, 0, 0))
        d.text((60, y), ln, font=f, fill=C.WHITE)
        y += lh
    if story:
        d.rounded_rectangle([140, H - 300, W - 140, H - 190], 55, fill=(22, 32, 80), outline=C.GOLD, width=3)
        d.text((W // 2, H - 245), 'Батафсил: Telegram @turon_new', font=C.BOLD(36), fill=C.GOLD, anchor='mm')
    else:
        C._footer(d, W, H - 110, 'Telegram: t.me/turon_new')
    return C._out(img)


def photo_feed(data, title, label):
    return _photo_card(data, title, label, 1350, 900, False)


def photo_story(data, title, label):
    return _photo_card(data, title, label, 1920, 1250, True)


def fit_feed(data):
    """Asl rasm: Instagram nisbatiga (4:5 ... 1.91:1) moslab, JPEG."""
    im = _open_img(data)
    r = im.width / im.height
    if r < 0.8:
        im = _blur_fill(im, 1080, 1350)
    elif r > 1.91:
        im = _blur_fill(im, 1080, 566)
    elif im.width > 1440:
        im = im.resize((1440, int(1440 / r)), Image.LANCZOS)
    return C._out(im)


def vertical_image(data):
    """Asl rasm istoriya/Reels uchun 1080x1920 (xira fon ustida)."""
    return C._out(_blur_fill(_open_img(data), 1080, 1920))


def video_vertical(data, max_s=60, mood='politics'):
    """Asl video: 1080x1920 ga moslab (xira fon), asl ovozi bilan, H.264/AAC."""
    import subprocess, tempfile
    d = tempfile.mkdtemp()
    src, out = d + '/s.mp4', d + '/o.mp4'
    open(src, 'wb').write(data)
    has_a = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index',
                            '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip() != ''
    vf = ("[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,"
          "eq=brightness=-0.25[bg];[b]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
          "[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[v]")
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', src]
    if not has_a:
        aud = d + '/m.wav'
        open(aud, 'wb').write(synth_music(mood, min(max_s, 60) + 1))
        cmd += ['-stream_loop', '-1', '-i', aud]
    cmd += ['-filter_complex', vf, '-map', '[v]', '-map', '0:a:0' if has_a else '1:a', '-t', str(max_s),
            '-shortest', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-c:a', 'aac', '-b:a', '128k',
            '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True, timeout=300)
    return open(out, 'rb').read()


def post_feed_jpg(jpg, text):
    url = upload_image(jpg)
    ig = _ig()
    cid = _fb(f'/{ig}/media', {'image_url': url, 'caption': caption_from(text)}, 'POST')['id']
    _wait(cid, 20, 3)
    return _fb(f'/{ig}/media_publish', {'creation_id': cid}, 'POST').get('id')


def _retry(fn, *a, **k):
    """Instagram vaqtinchalik xatosida (500, is_transient, timeout) 90 soniyadan keyin yana 2 marta urinadi."""
    for n in range(3):
        try:
            return fn(*a, **k)
        except Exception as e:
            if n == 2 or not re.search(r'is_transient"?\s*:\s*true|HTTP 5\d\d|timed out', str(e)):
                raise
            print(f'  Instagram vaqtinchalik xato, 90 s dan keyin qayta uriniladi ({n + 1}/2)', flush=True)
            time.sleep(90)


def post_reel_mp4(mp4, text, question=None):
    return _retry(_post_reel_mp4, mp4, text, question)


def _post_reel_mp4(mp4, text, question=None):
    url = upload_file(mp4, 'mp4', 'video/mp4')
    ig = _ig()
    cid = _fb(f'/{ig}/media', {'video_url': url, 'media_type': 'REELS', 'caption': caption_from(text, question),
                               'share_to_feed': 'true'}, 'POST')['id']
    _wait(cid)
    return _fb(f'/{ig}/media_publish', {'creation_id': cid}, 'POST').get('id')


def post_story_mp4(mp4):
    return _retry(_post_story_mp4, mp4)


def _post_story_mp4(mp4):
    url = upload_file(mp4, 'mp4', 'video/mp4')
    ig = _ig()
    cid = _fb(f'/{ig}/media', {'video_url': url, 'media_type': 'STORIES'}, 'POST')['id']
    _wait(cid)
    return _fb(f'/{ig}/media_publish', {'creation_id': cid}, 'POST').get('id')
# kalit yangilandi: 2026-12-01
