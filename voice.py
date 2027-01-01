"""O'z ovozi (Aisha, AISHA_API_KEY bo'lsa) yoki Sardor (uz-UZ-SardorNeural) ovozi bilan Instagram Reels / istoriya videosi.

Yangilik matnini o'zbekcha sun'iy ovoz o'qiydi, ekranda yangilik rasmi,
pastda o'qilayotgan so'zlar (kirillda) chiqib boradi, orqada "Urush rekviyemi" past ovozda.
"""
import asyncio, base64, html, io, json, os, re, subprocess, tempfile, time
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

VOICE = 'uz-UZ-SardorNeural'
W, H, FPS = 1080, 1920, 30
LEAD = 0.15  # ovoz birinchi soniyadayoq boshlanadi (statistika: 46% birinchi 3 soniyada o'tib ketardi)
CTA_S = 2.2  # oxirida "Обуна бўлинг" kartasi
HOOK_S = 1.6  # 21.12: boshida ekran o'rtasida katta savol-sarlavha (ko'pchilik 3 soniyada o'tib ketardi)
HERE = os.path.dirname(os.path.abspath(__file__))
RED = (200, 16, 46)

_FONTS = ['/usr/share/fonts/opentype/montserrat/Montserrat-ExtraBold.otf',
          '/usr/share/fonts/truetype/montserrat/Montserrat-ExtraBold.ttf',
          '/usr/share/fonts/truetype/montserrat/Montserrat-Bold.ttf',
          '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf',
          '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']


def _font(size):
    for p in _FONTS:
        if os.path.exists(p):
            f = ImageFont.truetype(p, size)
            if '[wght]' in p:
                try:
                    f.set_variation_by_name('ExtraBold')
                except Exception:
                    pass
            return f
    return ImageFont.load_default()


# ---------- kirill -> lotin (ovoz uchun) ----------
_C2L = {'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'ж': 'j', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l',
        'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'x', 'ц': 's',
        'ч': 'ch', 'ш': 'sh', 'щ': 'sh', 'ъ': '’', 'ь': '', 'ы': 'i', 'э': 'e', 'ю': 'yu', 'я': 'ya', 'ё': 'yo',
        'ў': 'o‘', 'қ': 'q', 'ғ': 'g‘', 'ҳ': 'h'}
_VOW = 'аеёиоуўэюяaeiou'


def to_latin_map(s):
    out, pos = [], []
    for i, ch in enumerate(s):
        lo = ch.lower()
        up = ch != lo
        if lo == 'е':
            prev = s[i - 1].lower() if i else ' '
            r = 'ye' if (not prev.isalpha() or prev in _VOW or prev in 'ъь') else 'e'
        elif lo in _C2L:
            r = _C2L[lo]
        else:
            r = ch
            up = False
        if up and r:
            nxt = s[i + 1] if i + 1 < len(s) else ''
            prv = s[i - 1] if i else ''
            r = r.upper() if (len(r) > 1 and (nxt.isupper() or (prv.isupper() and not nxt.islower()))) else r[0].upper() + r[1:]
        out.append(r)
        pos += [i] * len(r)
    return ''.join(out), pos


def to_latin(s):
    return to_latin_map(s)[0]


_L2C_MAP = dict(zip('abdfghijklmnopqrstuvxyz', 'абдфгҳижклмнопқрстувхйз'))
_L2C_PAIRS = {'sh': 'ш', 'ch': 'ч', 'yo': 'ё', 'yu': 'ю', 'ya': 'я', 'ye': 'е'}
_AP = "'‘’ʻʼ`"


def to_cyr(w):
    out, i = [], 0
    while i < len(w):
        ch = w[i]; nxt = w[i + 1] if i + 1 < len(w) else ''; lc = ch.lower(); up = ch.isupper()
        c = (lambda x: x.upper()) if up else (lambda x: x)
        if lc in 'og' and nxt and nxt in _AP:
            out.append(c({'o': 'ў', 'g': 'ғ'}[lc])); i += 2; continue
        if (ch + nxt).lower() in _L2C_PAIRS:
            out.append(c(_L2C_PAIRS[(ch + nxt).lower()])); i += 2; continue
        if lc == 'e':
            prev = w[i - 1] if i else ''
            out.append(c('э' if (not prev.isalpha() or prev in 'aeiouAEIOU') else 'е')); i += 1; continue
        if ch in _AP:
            out.append('ъ' if i and w[i - 1].isalpha() else ''); i += 1; continue
        out.append(c(_L2C_MAP[lc]) if lc in _L2C_MAP else ch); i += 1
    return ''.join(out)


_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d\u2B00-\u2BFF\u20E3]')


# qisqartmalarni to'liq o'qish (ЕИда -> Европа Иттифоқида)
_ABBR = {'АҚШ': 'Америка Қўшма Штатлари', 'АКШ': 'Америка Қўшма Штатлари',  # 01.01: to'liq o'qiladi
         'ЕИ': 'Европа Иттифоқи', 'ОАВ': 'оммавий ахборот воситалари', 'Йемен': 'Яман', 'ЙЕМЕН': 'ЯМАН',
         'Хутий': 'Ҳусий', 'хутий': 'ҳусий', 'ХУТИЙ': 'ҲУСИЙ', 'Хути': 'Ҳуси', 'хути': 'ҳуси'}  # 21.12: Yemen -> Yaman, xutiylar -> husiylar
_ABBR_RE = re.compile(r'(?<![А-Яа-яЁёЎўҚқҒғҲҳ])(' + '|'.join(_ABBR) + r')(?![А-ЯЁЎҚҒҲ])')


def _abbr(s):
    return _ABBR_RE.sub(lambda m: _ABBR[m.group(1)], s)


def speech_from_post(text, limit=650):
    """Telegram post matnidan o'qiladigan matn (emoji, xeshteg, imzosiz)."""
    t = re.sub(r'<[^>]+>', '', text or '')
    t = html.unescape(t)
    lines = []
    for ln in t.split('\n'):
        ln = _EMOJI.sub('', ln).strip()
        if not ln or '@turon_new' in ln or ln.startswith('#') or 't.me/' in ln or ln.startswith('👆'):
            continue
        if re.match(r'^Бу ҳақда .* хабар берди', ln):
            continue
        # Telegram matni qisqartirilib '…' bilan tugagan bo'lsa — chala gapni o'qimaymiz
        if re.search(r'(…|\.\.\.)\s*[»"]?$', ln):
            k = max(ln.rfind('. '), ln.rfind('! '), ln.rfind('? '))
            if k <= 0:
                continue
            ln = ln[:k + 1]
        if not re.search(r'[.!?…:]$', ln):
            ln += '.'
        lines.append(ln)
    s = ' '.join(lines)
    s = _abbr(s)
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) > limit:  # 22.12: ovoz gap o'rtasida to'xtamasin - faqat butun gaplar
        out = ''
        for x in re.split(r'(?<=[.!?…])\s+', s):
            if out and len(out) + 1 + len(x) > limit:
                break
            out = (out + ' ' + x).strip()
        if len(out) > limit + 160:  # birinchi gap juda uzun: vergulda kesib nuqta qo'yamiz
            cut = out[:limit + 160]
            k = cut.rfind(', ')
            out = (cut[:k] if k > limit // 2 else cut.rsplit(' ', 1)[0]).rstrip(',;:—- ') + '.'
        s = out
    return s


# ---------- ovoz: Aisha (o'z ovozi) ----------
AISHA_BASE = 'https://api.voicelab.uz'
AISHA_VOICE = os.environ.get('AISHA_VOICE_ID', 'voice_nAjmViMRQm1qQxVuYSdHeuKk')  # Farruh
LAST_ENGINE = ['']


def _vl(path, key, body=None, extra=None):
    import urllib.request, urllib.error
    h = {'Authorization': 'Bearer ' + key, 'User-Agent': 'turon-bot/1.0'}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h['Content-Type'] = 'application/json'
    h.update(extra or {})
    req = urllib.request.Request(AISHA_BASE + path if path.startswith('/') else path, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=150) as r:
            return r.status, r.headers.get('Content-Type', ''), r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'VoiceLab {e.code}: {e.read()[:300]!r}')


AISHA_OPT = {'speed': float(os.environ.get('AISHA_SPEED', '1.1')), 'tag': os.environ.get('AISHA_TAG', ''),
             'commas': os.environ.get('AISHA_COMMAS', '0') == '1'}


def _aisha_prep(t):
    # vergul oldidagi so'z cho'zilib o'qilmasin: vergullarni olib tashlaymiz (gap oxiridagi nuqtalar qoladi)
    if not AISHA_OPT['commas']:
        t = re.sub(r'\s*[,;:]\s*', ' ', t)
        t = re.sub(r'\s*[«»"“”]\s*', ' ', t)
        t = re.sub(r'\s+—\s+', ' ', t)
    if AISHA_OPT['tag']:
        t = AISHA_OPT['tag'] + ' ' + t
    return re.sub(r'  +', ' ', t).strip()


def _aisha_chunk(text, key):
    import urllib.request, uuid
    body = {'text': _aisha_prep(text), 'language': 'uz', 'voice_id': AISHA_VOICE}
    if AISHA_OPT['speed'] and AISHA_OPT['speed'] != 1:
        body['speed'] = AISHA_OPT['speed']
    st, ct, data = _vl('/v1/tts', key, body,
                       {'Idempotency-Key': 'turon-' + uuid.uuid4().hex})
    if st == 200 and 'audio' in ct:
        return data
    j = json.loads(data)
    url = j.get('status_url') or f"/v1/tts/generations/{j.get('id')}"
    for _ in range(90):
        time.sleep(2)
        _, _, g = _vl(url, key)
        g = json.loads(g)
        if g.get('status') == 'completed':
            with urllib.request.urlopen(g['audio_url'], timeout=120) as r:
                return r.read()
        if g.get('status') == 'failed':
            raise RuntimeError('VoiceLab failed: ' + str(g.get('error'))[:200])
    raise RuntimeError('VoiceLab: kutish vaqti tugadi')


def _dur(path):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                          '-of', 'csv=p=0', path]))


_U = ['', 'bir', 'ikki', 'uch', 'to‘rt', 'besh', 'olti', 'yetti', 'sakkiz', 'to‘qqiz']
_T = ['', 'o‘n', 'yigirma', 'o‘ttiz', 'qirq', 'ellik', 'oltmish', 'yetmish', 'sakson', 'to‘qson']
_BIG = [(10 ** 9, 'milliard'), (10 ** 6, 'million'), (1000, 'ming')]


def _num(n):
    """Butun son -> o'zbekcha so'z ('100' -> 'yuz', '1500' -> 'bir ming besh yuz')."""
    if n == 0:
        return 'nol'
    out = []
    for v, w in _BIG:
        if n >= v:
            q, n = divmod(n, v)
            out.append(_num(q) + ' ' + w)  # 1945 -> 'bir ming ...' (foydalanuvchi so'rovi)
    if n >= 100:
        q, n = divmod(n, 100)
        out.append('yuz' if q == 1 else _U[q] + ' yuz')
    if n >= 10:
        out.append(_T[n // 10]); n %= 10
    if n:
        out.append(_U[n])
    return ' '.join(out)


def _ord(words):
    return words + ('nchi' if words[-1] in 'aeiou' else 'inchi')


def say_numbers(t):
    """Raqamlarni o'qiladigan so'zga aylantiradi (ovoz '100'ni 'bir yuz' demasligi uchun)."""
    t = re.sub(r'(?<![A-Za-z])G\s?-?\s?20(?!\d)', 'Je yigirma', t)  # G20 -> Je yigirma
    t = re.sub(r'\s*(…|\.{2,})', '.', t)  # 'tergovi…' cho'zilib o'qilmasin
    t = re.sub(r'[\s\-–—]+$', '', t.strip())
    if t and not re.search(r'[.!?]$', t):
        t += '.'
    t = re.sub(r'(?<=\d)[ \u00a0](?=\d{3}\b)', '', t)          # 100 000 -> 100000
    t = re.sub(r'(\d+)[.,](\d+)\s*%', lambda m: f"{_num(int(m.group(1)))} butun {_num(int(m.group(2)))} foiz", t)
    t = re.sub(r'(\d+)\s*%', lambda m: _num(int(m.group(1))) + ' foiz', t)
    t = re.sub(r'(\d+)[.,](\d+)', lambda m: f"{_num(int(m.group(1)))} butun {_num(int(m.group(2)))}", t)
    t = re.sub(r'\b(\d+)-(?=[^\W\d])', lambda m: _ord(_num(int(m.group(1)))) + ' ', t)
    # yil (1000+) va oy nomlaridan oldingi son tartib son bo'lib o'qiladi: '2025 yilda' -> 'ikki ming yigirma beshinchi yilda'
    t = re.sub(r'\b(\d{4})\s+(?=yil(?!lik))', lambda m: _ord(_num(int(m.group(1)))) + ' ', t, flags=re.I)
    t = re.sub(r'\b([1-9]|[12]\d|3[01])\s+(?=(yanvar|fevral|mart|aprel|may|iyun|iyul|avgust|sentabr|oktabr|noyabr|dekabr)\w*)',
               lambda m: _ord(_num(int(m.group(1)))) + ' ', t, flags=re.I)
    t = re.sub(r'\b(\d{1,2})\s+(?=asr)', lambda m: _ord(_num(int(m.group(1)))) + ' ', t, flags=re.I)
    t = re.sub(r'(?<!\d)(\d{1,12})(?!\d)([^\W\d])?', lambda m: _num(int(m.group(1))) + (' ' + m.group(2) if m.group(2) else ''), t)
    return re.sub(r'  +', ' ', t)


def tts_aisha(text_cyr, key):
    """O'z ovozi (Aisha). So'z vaqtlari yo'q: gaplar bo'yicha bo'lib, ichida harf soniga qarab taqsimlaymiz."""
    sents = [s.strip() for s in re.split(r'(?<=[.!?…])\s+', text_cyr) if s.strip()]
    groups, cur = [], ''
    for s in sents:
        if cur and len(to_latin(cur + ' ' + s)) > 900:
            groups.append(cur); cur = s
        else:
            cur = (cur + ' ' + s).strip()
    if cur:
        groups.append(cur)
    d0 = tempfile.mkdtemp()
    parts, words, t0 = [], [], 0.0
    for i, g in enumerate(groups):
        for _i in range(3):  # 22.12: VoiceLab vaqtinchalik xatosi (504 timeout) bo'lsa qayta urinadi
            try:
                # 01.01: AQSH har qanday yozilishda (AQSH, AQShning, lotin/kirill aralash) to'liq: 'Amerika Qo‘shma Shtatlari'
                raw = _aisha_chunk(say_numbers(re.sub(r'\bAQSH', 'Amerika Qo‘shma Shtatlari', to_latin(g), flags=re.I)), key)
                break
            except Exception as e:
                if _i == 2 or not re.search(r'timeout|retryable|50[234]|kutish', str(e), re.I):
                    raise
                print(f'  VoiceLab: qayta urinish ({str(e)[:120]})', flush=True)
                time.sleep(20)
        src, wav = f'{d0}/r{i}', f'{d0}/p{i}.wav'
        open(src, 'wb').write(raw)
        # boshi/oxiridagi jimlikni kesamiz, 24 kHz mono
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af',
                        'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
                        'silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.25',
                        '-ar', '24000', '-ac', '1', wav], check=True)
        dur = _dur(wav)
        toks = g.split()
        wts = [len(w) + (4 if re.search(r'[.!?…]$', w) else 2 if re.search(r'[,;:]$', w) else 0) + 1 for w in toks]
        tot, acc = sum(wts) or 1, 0.0
        span = max(dur - 0.25, 0.5)
        for w, k in zip(toks, wts):
            s = t0 + span * acc / tot
            acc += k
            words.append([w, s, t0 + span * acc / tot])
        parts.append(wav)
        t0 += dur
    lst = f'{d0}/l.txt'
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
    mp3 = f'{d0}/a.mp3'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-c:a', 'libmp3lame', '-b:a', '128k', mp3], check=True)
    audio = open(mp3, 'rb').read()
    if len(audio) < 5000:
        raise RuntimeError('aisha ovoz chiqmadi')
    return audio, words


# ---------- kredit hisobi va ogohlantirish ----------
USAGE_FILE = os.path.join(HERE, 'voice_usage.json')
MONTH_CREDITS = int(os.environ.get('AISHA_MONTH_CREDITS', '60000'))
WARN_AT = float(os.environ.get('AISHA_WARN_AT', '0.8'))


def _usage():
    try:
        return json.load(open(USAGE_FILE, encoding='utf-8'))
    except Exception:
        return {}


def _usage_save(u):
    try:
        json.dump(u, open(USAGE_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    except Exception:
        pass


def _month():
    return time.strftime('%Y-%m', time.gmtime(time.time() + 5 * 3600))


def alert(title, body):
    """Egaga ogohlantirish: GitHub'da 'voicelab' belgili issue ochiladi (bir xil sarlavha bir marta)."""
    import urllib.request
    repo, tok = os.environ.get('GITHUB_REPOSITORY'), os.environ.get('GITHUB_TOKEN')
    print('OGOHLANTIRISH:', title, flush=True)
    if not (repo and tok):
        return
    h = {'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json', 'User-Agent': 'turon-bot'}
    try:
        q = urllib.request.Request(f'https://api.github.com/repos/{repo}/issues?state=open&labels=voicelab&per_page=50', headers=h)
        if any(i.get('title') == title for i in json.loads(urllib.request.urlopen(q, timeout=30).read())):
            return
        r = urllib.request.Request(f'https://api.github.com/repos/{repo}/issues', method='POST', headers=h,
                                   data=json.dumps({'title': title, 'body': body, 'labels': ['voicelab']}).encode())
        urllib.request.urlopen(r, timeout=30).read()
    except Exception as e:
        print('Ogohlantirish issue ochilmadi:', e, flush=True)


def _count(chars):
    u = _usage()
    m = _month()
    if u.get('month') != m:
        u = {'month': m, 'chars': 0, 'warned': False}
    u['chars'] = u.get('chars', 0) + chars
    u['ok_at'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(time.time() + 5 * 3600))
    if not u.get('warned') and u['chars'] >= MONTH_CREDITS * WARN_AT:
        u['warned'] = True
        alert(f'VoiceLab kreditlari {m}: {int(WARN_AT * 100)}% ishlatildi',
              f"Bu oy taxminan {u['chars']} / {MONTH_CREDITS} kredit sarflandi. Kredit tugasa bot Sardor ovoziga o'tadi.")
    _usage_save(u)


def _fail(err):
    u = _usage()
    day = time.strftime('%Y-%m-%d', time.gmtime(time.time() + 5 * 3600))
    u['fail'] = err[:300]
    u['fail_at'] = day
    _usage_save(u)
    if re.search(r'402|insufficient|credit|balance|plan|subscription|401|403', err, re.I):
        alert(f'VoiceLab ishlamadi {day}: kredit/tolov', 'Ozingizning ovozingiz bilan video qilib bolmadi, bot Sardor ovoziga otdi.\n\nXato: ' + err[:300])


def tts(text_cyr):
    key = os.environ.get('AISHA_API_KEY', '').strip()
    if key:
        try:
            r = tts_aisha(text_cyr, key)
            LAST_ENGINE[0] = 'aisha'
            _count(len(say_numbers(to_latin(text_cyr))))
            return r
        except Exception as e:
            print('Aisha TTS xato, Sardorga o‘tdim:', str(e)[:300], flush=True)
            _fail(str(e))
    LAST_ENGINE[0] = 'edge'
    return tts_edge(text_cyr)


# ---------- ovoz: Sardor (edge-tts, zaxira) ----------
def tts_edge(text_cyr):
    import edge_tts
    lat, pos = to_latin_map(text_cyr)
    async def go():
        try:
            c = edge_tts.Communicate(lat, VOICE, rate='+5%', boundary='WordBoundary')
        except TypeError:
            c = edge_tts.Communicate(lat, VOICE, rate='+5%')
        audio, words = bytearray(), []
        async for ch in c.stream():
            if ch['type'] == 'audio':
                audio += ch['data']
            elif ch['type'] == 'WordBoundary':
                s = ch['offset'] / 1e7
                words.append([ch['text'], s, s + ch['duration'] / 1e7])
        return bytes(audio), words
    audio, words = asyncio.run(go())
    if len(audio) < 5000:
        raise RuntimeError('ovoz chiqmadi')
    # har bir so'z ekranda asl matndagi ko'rinishida (kirill yoki lotin) chiqadi
    low, cur = lat.lower(), 0
    for w in words:
        k = low.find(w[0].lower(), cur)
        if k < 0 or k - cur > 40 or not w[0]:
            w[0] = to_cyr(w[0])
            continue
        e = k + len(w[0])
        a, b = pos[k], pos[e - 1] + 1
        while b < len(text_cyr) and text_cyr[b] in '.,!?:;»"':
            b += 1
        w[0] = text_cyr[a:b].strip()
        cur = e
    return audio, words


FULL_VIDEO = True  # 29.12: asl video butun ekranda (kartochka emas)
WAR_MUSIC_URL = 'https://cdn.pixabay.com/download/audio/2026/12/07/audio_b415054e83.mp3?filename=viacheslavstarostin-war-war-music-647796.mp3'  # 27.12: urush Reels uchun (Pixabay, A3)


def _music(seconds, out, war=False):
    if war:
        try:
            import urllib.request
            r = urllib.request.Request(WAR_MUSIC_URL, headers={'User-Agent': 'Mozilla/5.0'})
            data = urllib.request.urlopen(r, timeout=60).read()
            if len(data) > 50000:
                open(out, 'wb').write(data)
                return True
        except Exception as e:
            print('  Urush musiqasi yuklanmadi:', e, flush=True)
    md = os.path.join(HERE, 'music')
    for f in sorted(os.listdir(md)) if os.path.isdir(md) else []:
        fp = os.path.join(md, f)
        data = open(fp, 'rb').read()
        if f.endswith('.b64'):
            data = base64.b64decode(data)
        open(out, 'wb').write(data)
        return True
    return False


# ---------- rasm ----------
def _wrap(d, text, f, maxw):
    lines, line = [], ''
    for w in text.split():
        t = (line + ' ' + w).strip()
        if d.textlength(t, font=f) > maxw and line:
            lines.append(line); line = w
        else:
            line = t
    if line:
        lines.append(line)
    return lines


def _chunks(words):
    ch, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 4 or w[0][-1:] in '.!?' or (w[0][-1:] in ',:;' and len(cur) >= 2):
            ch.append(cur); cur = []
    if cur:
        ch.append(cur)
    return ch


def _flag_codes(text):
    """Post matnidagi bayroq emojilari -> davlat kodlari (🇺🇸 -> 'us'), ko'pi bilan 3 ta."""
    out = []
    for a, b in re.findall('([\U0001F1E6-\U0001F1FF])([\U0001F1E6-\U0001F1FF])', text or ''):
        cc = chr(ord(a) - 0x1F1E6 + 97) + chr(ord(b) - 0x1F1E6 + 97)
        if cc not in out:
            out.append(cc)
    return out[:3]


_FLAGS = {}


def _flag_img(cc):
    if cc not in _FLAGS:
        _FLAGS[cc] = None
        try:
            import urllib.request
            req = urllib.request.Request(f'https://flagcdn.com/w640/{cc}.png', headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=20) as r:
                _FLAGS[cc] = Image.open(io.BytesIO(r.read())).convert('RGB')
        except Exception as e:
            print(f'  Bayroq yuklanmadi ({cc}): {e}', flush=True)
    return _FLAGS[cc]


def _flag_card(codes, cw, ch):
    """Yangilik rasmi bo'lmasa: xabardagi davlatlar bayroqlari yonma-yon (1-3 ta)."""
    fl = [f for f in (_flag_img(c) for c in codes or []) if f is not None]
    if not fl:
        return None
    card = Image.new('RGB', (cw, ch), (22, 32, 80))
    n, gap = len(fl), 40
    slot = min((cw - gap * (n + 1)) // n, 640)
    x0 = (cw - (slot * n + gap * (n - 1))) // 2
    for i, f in enumerate(fl):
        fw = slot
        fh = int(f.height * fw / f.width)
        if fh > ch - 100:
            fh = ch - 100
            fw = int(f.width * fh / f.height)
        f = f.resize((fw, fh), Image.LANCZOS)
        m = Image.new('L', (fw, fh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, fw - 1, fh - 1), 16, fill=255)
        x, y = x0 + i * (slot + gap) + (slot - fw) // 2, (ch - fh) // 2
        sh = Image.new('L', (fw, fh), 0)
        ImageDraw.Draw(sh).rounded_rectangle((0, 0, fw - 1, fh - 1), 16, fill=120)
        card.paste((0, 0, 0), (x + 8, y + 10), sh.filter(ImageFilter.GaussianBlur(6)))
        card.paste(f, (x, y), m)
    return card


def render(audio, words, head, label, img_data=None, full_jpg=None, caption=True, brand=True, flags=None, latin=False, video_data=None):
    """1080x1920 video: yangilik rasmi + sarlavha + ovozga mos yozuv + musiqa."""
    d0 = tempfile.mkdtemp()
    vo, mu, out = d0 + '/v.mp3', d0 + '/m.ogg', d0 + '/o.mp4'
    open(vo, 'wb').write(audio)
    words = [[w[0], w[1] + LEAD, w[2] + LEAD] for w in words]
    _war = bool(re.search('УРУШ|URUSH', (label or '').upper()))
    _T = to_latin if latin else (lambda s: s)  # Instagram uchun lotin yozuvi (17.12)
    if latin:
        words = [[to_latin(w[0]), w[1], w[2]] for w in words]
        head, label = to_latin(head or ''), to_latin(label or '')
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', vo]))
    total = LEAD + dur + 1.0  # 27.12: 'Obuna bo'ling' kartasi olib tashlandi
    cta_t = LEAD + dur + 0.4

    CW, CH, CX, CY = 1000, 562, 40, 470
    big = None
    if full_jpg:
        base = Image.open(io.BytesIO(full_jpg)).convert('RGB').resize((W, H))
        bg = base
    elif img_data:
        im = Image.open(io.BytesIO(img_data)).convert('RGB')
        s = max(W / im.width, H / im.height)
        bg = im.resize((int(im.width * s) + 1, int(im.height * s) + 1)).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(40))
        bg = ImageEnhance.Brightness(bg).enhance(0.35)
        r = CW / CH
        if im.width / im.height > r:  # keng rasm: balandlikka moslab kesamiz
            nh = im.height; nw = int(nh * r)
            im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, nh))
        else:
            nw = im.width; nh = int(nw / r)
            im = im.crop((0, max(0, (im.height - nh) // 3), nw, max(0, (im.height - nh) // 3) + nh))
        big = im.resize((int(CW * 1.25), int(CH * 1.25)), Image.LANCZOS)
    else:
        bg = Image.new('RGB', (W, H), (12, 20, 56))
        card = _flag_card(flags, CW, CH) if flags else None  # rasm yo'q: davlatlar bayroqlari
        if card is not None:
            big = card.resize((int(CW * 1.25), int(CH * 1.25)), Image.LANCZOS)
    VW, VH = CW, CH
    vid = None
    if video_data and not full_jpg:  # 22.12: asl video kartochka ichida o'ynaydi (ovozi o'chiq)
        vp = d0 + '/src.mp4'
        open(vp, 'wb').write(video_data)
        first = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', vp, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-'],
                               capture_output=True).stdout
        im0 = Image.open(io.BytesIO(first)).convert('RGB')
        s0 = max(W / im0.width, H / im0.height)
        bg = im0.resize((int(im0.width * s0) + 1, int(im0.height * s0) + 1)).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(40))
        bg = ImageEnhance.Brightness(bg).enhance(0.35)
        big = im0.resize((CW, CH))
        VW, VH = (W, H) if FULL_VIDEO else (CW, CH)  # 29.12: video butun ekranda
        vf = f'scale={VW}:{VH}:force_original_aspect_ratio=increase,crop={VW}:{VH},fps={FPS}'
        vid = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-stream_loop', '-1', '-i', vp, '-an', '-vf', vf,
                                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    mask = Image.new('L', (CW, CH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, CW, CH), 28, fill=255)

    fS, fT, fB, fL = _font(60), _font(34), _font(36), _font(56)
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    if vid is not None and FULL_VIDEO:  # 29.12: yozuvlar o'qilishi uchun yuqori/pastki soya
        for yy in range(0, 620):
            d.line([(0, yy), (W, yy)], fill=(0, 0, 0, int(190 * (1 - yy / 620))))
        for yy in range(1050, H):
            d.line([(0, yy), (W, yy)], fill=(0, 0, 0, int(200 * (yy - 1050) / (H - 1050))))
    if not full_jpg:
        if brand:
            d.text((60, 110), 'TURON', font=fL, fill=(255, 255, 255))
            lab = (label or _T('ЯНГИЛИК')).lstrip('#').replace('_', ' ')
            pw = d.textlength(lab, font=fT) + 50
            d.rounded_rectangle((W - 60 - pw, 112, W - 60, 172), 30, fill=RED)
            d.text((W - 60 - pw / 2, 142), lab, font=fT, fill='white', anchor='mm')
        top, bot = 215, (CY - 25) if big else 900
        size = 64
        while size > 38:
            fH = _font(size)
            lines = _wrap(d, head, fH, W - 110)
            if len(lines) * size * 1.22 <= bot - top:
                break
            size -= 4
        lines = lines[:4]
        y = top + (bot - top - len(lines) * size * 1.22) / 2
        for ln in lines:
            d.text((W / 2, y), ln, font=fH, fill='white', anchor='ma', stroke_width=2, stroke_fill=(0, 0, 0))
            y += size * 1.22
        if brand:
            txt = _T('Батафсил: Telegram @turon_new')
            pw = d.textlength(txt, font=fB) + 70
            d.rounded_rectangle((W / 2 - pw / 2, 1690, W / 2 + pw / 2, 1770), 40, fill=(255, 255, 255))  # 27.12: oq fon
            d.text((W / 2, 1730), txt, font=fB, fill=(12, 20, 56), anchor='mm')  # to'q ko'k yozuv
    static = L
    chunks = _chunks(words) if caption else []
    cta = None
    if False:  # 27.12: yakuniy 'Obuna bo'ling' kartasi o'chirildi (pastdagi Telegram yozuvi qoladi)
        cta = Image.new('RGBA', (W, H), (0, 0, 0, 170))
        dc = ImageDraw.Draw(cta)
        dc.rounded_rectangle((90, 760, W - 90, 1160), 48, fill=RED)
        dc.text((W / 2, 870), _T('ОБУНА БЎЛИНГ'), font=_font(84), fill='white', anchor='mm')
        dc.text((W / 2, 975), _T('Энг муҳим янгиликлар'), font=_font(48), fill='white', anchor='mm')
        dc.text((W / 2, 1040), _T('ҳар куни — @turon_new'), font=_font(48), fill='white', anchor='mm')

    hook = None
    if brand and not full_jpg and head:  # 21.12: birinchi HOOK_S soniya — katta sarlavha o'rtada
        hook = Image.new('RGBA', (W, H), (0, 0, 0, 150))
        dh = ImageDraw.Draw(hook)
        hs = 96
        while hs > 60:
            hl = _wrap(dh, head, _font(hs), W - 140)
            if len(hl) <= 4:
                break
            hs -= 6
        hl = hl[:5]
        y = H / 2 - len(hl) * hs * 1.18 / 2
        for ln in hl:
            dh.text((W / 2, y), ln, font=_font(hs), fill=(255, 255, 255), anchor='ma', stroke_width=6, stroke_fill=(0, 0, 0))  # 27.12: oq yozuv, qora chegara
            y += hs * 1.18

    def frame(t):
        if full_jpg:
            z = 1 + 0.004 * t
            ww, hh = W / z, H / z
            fr = bg.resize((W, H), Image.BILINEAR, box=((W - ww) / 2, (H - hh) / 2, (W + ww) / 2, (H + hh) / 2))
        else:
            fr = bg.copy()
        if vid is not None:
            buf = vid.stdout.read(VW * VH * 3)
            if len(buf) == VW * VH * 3:
                if FULL_VIDEO:
                    fr = Image.frombytes('RGB', (W, H), buf)
                else:
                    fr.paste(Image.frombytes('RGB', (CW, CH), buf), (CX, CY), mask)
        elif big is not None:
            z = min(1 + 0.008 * t, 1.25)
            ww, hh = big.width / z, big.height / z
            box = ((big.width - ww) / 2, (big.height - hh) / 2, (big.width + ww) / 2, (big.height + hh) / 2)
            fr.paste(big.resize((CW, CH), Image.BILINEAR, box=box), (CX, CY), mask)
        fr.paste(static, (0, 0), static)
        if hook is not None and t < HOOK_S:
            fr.paste(hook, (0, 0), hook)
            return fr
        if cta is not None and t >= cta_t:
            fr.paste(cta, (0, 0), cta)
            return fr
        c = next((c for c in chunks if c[0][1] - 0.05 <= t <= c[-1][2] + 0.5), None)
        if c:
            dd = ImageDraw.Draw(fr)
            lines, line, lw = [], [], 0
            for w in c:
                ww_ = dd.textlength(w[0] + ' ', font=fS)
                if lw + ww_ > W - 100 and line:
                    lines.append(line); line, lw = [], 0
                line.append(w); lw += ww_
            lines.append(line)
            y = (1170 if big is not None else 1150) if len(lines) > 1 else (1220 if big is not None else 1200)
            for ln in lines:
                tw = sum(dd.textlength(w[0] + ' ', font=fS) for w in ln) - dd.textlength(' ', font=fS)
                x = (W - tw) / 2
                for w in ln:
                    col = (255, 214, 0) if w[1] <= t <= w[2] + 0.05 else (255, 255, 255)
                    dd.text((x, y), w[0], font=fS, fill=col, stroke_width=4, stroke_fill=(0, 0, 0))
                    x += dd.textlength(w[0] + ' ', font=fS)
                y += 82
        return fr

    has_m = _music(total, mu, war=_war)
    ms = int(LEAD * 1000)
    fc = f"[1:a]adelay={ms}|{ms},loudnorm=I=-16:TP=-1.5,apad[v]"
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', vo]
    if has_m:
        cmd += ['-stream_loop', '-1', '-i', mu]
        fc += f";[2:a]loudnorm=I={-29 if _war else -32}:TP=-8,afade=t=in:d=1,afade=t=out:st={total - 1.5:.2f}:d=1.5[m];[v][m]amix=inputs=2:duration=shortest:normalize=0[a]"
    else:
        fc += ';[v]anull[a]'
    cmd += ['-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-t', f'{total:.2f}', '-c:v', 'libx264', '-preset', 'veryfast',
            '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for k in range(int(total * FPS)):
            p.stdin.write(frame(k / FPS).tobytes())
    finally:
        p.stdin.close()
        p.wait(timeout=300)
        if vid is not None:
            vid.kill()
    if p.returncode:
        raise RuntimeError('ffmpeg xato')
    return open(out, 'rb').read()


def news_video(post_text, head, label, img_data=None, video_data=None):  # 29.12: asl video bo'lsa butun ekranda
    # o'z ovozi pullik (1 harf = 1 kredit): matnni qisqaroq o'qiymiz
    speech = speech_from_post(post_text, limit=260 if os.environ.get('AISHA_API_KEY') else 650)  # 21.12: 360->260, Reels 20-25 soniya
    if label and label.startswith('#'):
        speech = 'Tezkor xabar. ' + speech if not speech.lower().startswith('тезкор') else speech
    audio, words = tts(speech)
    _LAST.clear()
    flags = _flag_codes(post_text)
    _LAST.update(audio=audio, words=[list(w) for w in words], head=head, label=label, img=img_data, flags=flags, video=video_data)
    return render(audio, words, head, label, img_data=img_data, flags=flags, video_data=video_data)


_LAST = {}


def last_video_latin():
    """Oxirgi yangilik videosi Instagram uchun lotin yozuvida (ovoz qayta yozilmaydi)."""
    L = _LAST
    return render(L['audio'], [list(w) for w in L['words']], L['head'], L['label'], img_data=L['img'], flags=L.get('flags'), latin=True, video_data=L.get('video'))


def last_video_plain():
    """Oxirgi yangilik videosi YouTube uchun: TURON, belgi va 'Batafsil' yozuvisiz (ovoz qayta yozilmaydi)."""
    L = _LAST
    return render(L['audio'], [list(w) for w in L['words']], L['head'], L['label'], img_data=L['img'], brand=False, flags=L.get('flags'), video_data=L.get('video'))


def digest_video(items, card_jpg):
    parts = ['Kunning eng muhim yangiliklari.']
    nums = ['Birinchi', 'Ikkinchi', 'Uchinchi', 'To‘rtinchi', 'Beshinchi']
    for i, x in enumerate(items[:5]):
        x = _EMOJI.sub('', x).strip()
        x = re.sub(r'^[\W\d]+', '', x).strip()
        if not re.search(r'[.!?]$', x):
            x += '.'
        parts.append(f'{nums[i]}. {x}')
    audio, words = tts(' '.join(parts))
    return render(audio, words, '', '', full_jpg=card_jpg, caption=False)
