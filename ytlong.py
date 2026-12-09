"""YouTube uchun 2 kunda bir katta (gorizontal 16:9) video: oxirgi 2 kunning eng shov-shuvli BITTA xabari.

Har 2 kunda ~18:00 (Toshkent) bot @turon_new kanalining oxirgi 2 kunlik postlarini o'qiydi, AI eng shov-shuvlisini
tanlaydi, uni to'liq ovoz (Farruh / zaxira Sardor) bilan o'qitib, rasmi bilan 1920x1080 video qiladi va YouTube'ga
oddiy video (Shorts emas) sifatida yuklaydi. Boshlovchi "eng shov-shuvli" demaydi, raqamlar yo'q.
"""
import html, io, json, os, re, subprocess, tempfile, time, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import voice as VO

W, H, FPS = 1920, 1080, 25
RED = (200, 16, 46)
YELLOW = (255, 214, 0)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
SKIP = re.compile(r'дайжест|валюта курс|курслари|намоз вақт|об-ҳаво|ob-havo|namoz', re.I)
UZ_MONTHS = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь']
LAT_MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']


def _get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def _text(block):
    m = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', block, re.S)
    if not m:
        return ''
    t = re.sub(r'<br\s*/?>', '\n', m.group(1))
    t = re.sub(r'<[^>]+>', '', t)
    return html.unescape(t).strip()


def recent_posts(channel='turon_new', days=2):
    """Kanalning oxirgi `days` kunlik (Toshkent sanasi) postlari: [{'text','img','ts','id'}], eskisidan yangisiga."""
    now = time.time() + 5 * 3600
    want = {time.strftime('%Y-%m-%d', time.gmtime(now - 86400 * k)) for k in range(days)}
    first = min(want)
    posts, url = {}, f'https://t.me/s/{channel}'
    for _ in range(8):
        page = _get(url).decode('utf-8', 'ignore')
        blocks = re.split(r'(?=<div class="tgme_widget_message_wrap)', page)
        oldest, older_seen = None, False
        for b in blocks:
            pid = re.search(r'data-post="[^/]+/(\d+)"', b)
            tm = re.search(r'<time[^>]*datetime="([^"]+)"', b)
            if not (pid and tm):
                continue
            pid = int(pid.group(1))
            oldest = pid if oldest is None else min(oldest, pid)
            ts = time.mktime(time.strptime(tm.group(1)[:19], '%Y-%m-%dT%H:%M:%S')) - time.timezone
            day = time.strftime('%Y-%m-%d', time.gmtime(ts + 5 * 3600))
            if day < first:
                older_seen = True
            if day not in want:
                continue
            img = re.search(r"tgme_widget_message_(?:photo_wrap|video_thumb)[^>]*background-image:url\('([^']+)'\)", b)
            txt = _text(b)
            if txt and not SKIP.search(txt[:200]):
                posts[pid] = {'id': pid, 'text': txt, 'img': img.group(1) if img else None, 'ts': ts}
        if not oldest or older_seen or len(posts) > 80:
            break
        url = f'https://t.me/s/{channel}?before={oldest}'
    return [posts[k] for k in sorted(posts)]


def headline(text):
    lines = [l for l in text.strip().split('\n') if l.strip() and not l.strip().startswith('#')]
    first = VO._EMOJI.sub('', lines[0] if lines else '')
    first = re.sub(r'^[\W\d_]+', '', first).strip()
    return first


PICK_PROMPT = """Below are the posts of the last 2 days from our Uzbek news Telegram channel (numbered).
Choose the ONE most sensational and important story for a YouTube evening video: world politics, war and big events first.
Return ONLY JSON: {"pick": n}

%s"""


def pick1(posts, key, model, log=print):
    if not posts:
        return None
    if key and len(posts) > 1:
        try:
            lines = '\n'.join(f'{i}. {headline(p["text"])[:200]}' for i, p in enumerate(posts))
            body = json.dumps({'model': model, 'max_tokens': 1000,
                               'messages': [{'role': 'user', 'content': PICK_PROMPT % lines}]}).encode()
            req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, headers={
                'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.loads(r.read())
            t = ''.join(p.get('text', '') for p in out.get('content', []))
            i = int(json.loads(t[t.index('{'):t.rindex('}') + 1])['pick'])
            if 0 <= i < len(posts):
                return posts[i]
        except Exception as e:
            log(f'  YouTube katta video: AI tanlov ishlamadi ({e})')
    withimg = [p for p in posts if p.get('img')] or posts
    return max(withimg, key=lambda p: len(p['text']))


# ---------- chizish ----------
def _cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, max(0, (im.height - h) // 3)
    return im.crop((x, y, x + w, y + h))


def build(item, log=print):
    """Bitta xabar: to'liq ekranli rasm (sekin harakat), pastda sarlavha paneli va ovozga mos yozuv. -> (mp4, sarlavha)"""
    tl = time.gmtime(time.time() + 5 * 3600)
    date_txt = f'{tl.tm_mday}-{UZ_MONTHS[tl.tm_mon - 1]}, {tl.tm_year}'
    d0 = tempfile.mkdtemp()
    head = headline(item['text'])
    speech = VO.speech_from_post(item['text'], limit=int(os.environ.get('YT_LONG_CHARS', '1000')))
    audio, words = VO.tts(speech)
    LEAD = 2.5  # boshida 2.5 s sarlavha (ovozsiz)
    vo = f'{d0}/v.mp3'
    open(vo, 'wb').write(audio)
    dur = VO._dur(vo)
    words = [[w[0], w[1] + LEAD, w[2] + LEAD] for w in words]
    total = LEAD + dur + 2.0

    img = None
    if item.get('img'):
        try:
            img = Image.open(io.BytesIO(_get(item['img']))).convert('RGB')
        except Exception as e:
            log(f'  YouTube katta video: rasm yuklanmadi ({e})')
    if img is None:
        img = Image.new('RGB', (W, H), (12, 20, 56))
    big = _cover(img, int(W * 1.18), int(H * 1.18))
    # pastki qoraytirish (gradient)
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(H // 2, H):
        a = int(215 * ((y - H / 2) / (H / 2)) ** 1.4)
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    # sarlavha paneli
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    fD = VO._font(30)
    size = 60
    while size > 36:
        fH = VO._font(size)
        lines = VO._wrap(d, head, fH, W - 260)
        if len(lines) <= 2:
            break
        size -= 4
    lines = lines[:2]
    box_h = int(len(lines) * size * 1.22 + 40)
    y0 = H - 70 - box_h
    d.rectangle((90, y0, 100, y0 + box_h), fill=RED)
    pw = d.textlength(date_txt, font=fD) + 40
    d.rounded_rectangle((90, y0 - 62, 90 + pw, y0 - 14), 24, fill=RED)
    d.text((90 + pw / 2, y0 - 38), date_txt, font=fD, fill='white', anchor='mm')
    y = y0 + 20
    for ln in lines:
        d.text((130, y), ln, font=fH, fill='white', stroke_width=2, stroke_fill=(0, 0, 0))
        y += size * 1.22
    cap_y = y0 - 190
    # kirish: katta sarlavha markazda
    I = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    di = ImageDraw.Draw(I)
    fI = VO._font(78)
    il = VO._wrap(di, head, fI, W - 300)[:4]
    yy = H / 2 - len(il) * 78 * 1.2 / 2
    for ln in il:
        di.text((W / 2, yy), ln, font=fI, fill='white', anchor='ma', stroke_width=3, stroke_fill=(0, 0, 0))
        yy += 78 * 1.2
    fS = VO._font(54)
    chunks = VO._chunks(words)

    def frame(tt):
        # sekin yaqinlashish + biroz suzish (Ken Burns)
        z = 1 + 0.12 * min(tt / total, 1)
        ww, hh = big.width / (z * 1.0), big.height / (z * 1.0)
        ww, hh = min(ww, big.width), min(hh, big.height)
        cx = big.width / 2 + (tt / total - 0.5) * (big.width - ww) * 0.8
        cy = big.height / 2
        box = (cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2)
        fr = big.resize((W, H), Image.BILINEAR, box=box)
        if tt < LEAD + 0.4:
            k = 1 if tt < LEAD else max(0, 1 - (tt - LEAD) / 0.4)
            dark = Image.new('RGB', (W, H))
            fr = Image.blend(fr, dark, 0.55 * k)
            fr.paste(I, (0, 0), I if k == 1 else Image.eval(I.getchannel('A'), lambda a: int(a * k)))
            if tt < 0.5:
                fr = Image.blend(Image.new('RGB', (W, H)), fr, tt / 0.5)
            if k == 1:
                return fr
        fr.paste(shade, (0, 0), shade)
        fr.paste(L, (0, 0), L)
        c = next((c for c in chunks if c[0][1] - 0.05 <= tt <= c[-1][2] + 0.5), None)
        if c:
            dd = ImageDraw.Draw(fr)
            tw = dd.textlength(' '.join(w[0] for w in c), font=fS)
            x = (W - tw) / 2
            for w in c:
                col = YELLOW if w[1] <= tt <= w[2] + 0.05 else (255, 255, 255)
                dd.text((x, cap_y), w[0], font=fS, fill=col, stroke_width=4, stroke_fill=(0, 0, 0))
                x += dd.textlength(w[0] + ' ', font=fS)
        if tt > total - 1.0:
            fr = Image.blend(Image.new('RGB', (W, H)), fr, max(0, (total - tt)))
        return fr

    mu, out = f'{d0}/m.ogg', f'{d0}/o.mp4'
    has_m = VO._music(total, mu)
    ms = int(LEAD * 1000)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', vo]
    fc = f'[1:a]adelay={ms}|{ms},loudnorm=I=-16:TP=-1.5,apad[v]'
    if has_m:
        cmd += ['-stream_loop', '-1', '-i', mu]
        fc += f";[2:a]loudnorm=I=-30:TP=-8,afade=t=in:d=1,afade=t=out:st={total - 2:.2f}:d=2[m];[v][m]amix=inputs=2:duration=shortest:normalize=0[a]"
    else:
        fc += ';[v]anull[a]'
    cmd += ['-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-t', f'{total:.2f}', '-c:v', 'libx264', '-preset', 'veryfast',
            '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for k in range(int(total * FPS)):
            p.stdin.write(frame(k / FPS).tobytes())
    finally:
        p.stdin.close()
        p.wait(timeout=600)
    if p.returncode:
        raise RuntimeError('ffmpeg xato')
    return open(out, 'rb').read(), head


def title_and_desc(head, text):
    """Sarlavha = xabar sarlavhasi; tavsif = post matni (Telegram imzosisiz) + kanal havolasi."""
    body = re.sub(r'👆.*', '', text, flags=re.S).strip()
    body = '\n'.join(l for l in body.split('\n') if not l.strip().startswith('#'))
    return head, body.strip() + '\n\n📲 Telegram: t.me/turon_new'
