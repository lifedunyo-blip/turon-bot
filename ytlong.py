"""YouTube uchun 2 kunda bir katta (gorizontal 16:9, ~2 daqiqa) video: oxirgi 2 kunning eng shov-shuvli 3 ta xabari.

Har 2 kunda ~18:00 (Toshkent) bot @turon_new kanalining oxirgi 2 kunlik postlarini o'qiydi, AI eng shov-shuvli 3 tasini
tanlaydi, har birini ovoz (Farruh / zaxira Sardor) bilan o'qitib, rasmi bilan 1920x1080 video qiladi va YouTube'ga
oddiy video (Shorts emas) sifatida yuklaydi.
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
Choose the 3 MOST sensational and important stories for a YouTube evening video: world politics, war and big events first.
They must be 3 DIFFERENT events (no duplicates). Return ONLY JSON: {"pick": [n1, n2, n3]} ordered from most to least sensational.

%s"""


def pick3(posts, key, model, log=print):
    if len(posts) <= 3:
        return posts
    if key:
        try:
            lines = '\n'.join(f'{i}. {headline(p["text"])[:200]}' for i, p in enumerate(posts))
            body = json.dumps({'model': model, 'max_tokens': 100,
                               'messages': [{'role': 'user', 'content': PICK_PROMPT % lines}]}).encode()
            req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, headers={
                'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.loads(r.read())
            t = ''.join(p.get('text', '') for p in out.get('content', []))
            idx = [int(i) for i in json.loads(t[t.index('{'):t.rindex('}') + 1])['pick'] if 0 <= int(i) < len(posts)]
            idx = list(dict.fromkeys(idx))[:3]
            if len(idx) == 3:
                return [posts[i] for i in idx]
        except Exception as e:
            log(f'  YouTube katta video: AI tanlov ishlamadi ({e})')
    return sorted(posts, key=lambda p: len(p['text']), reverse=True)[:3]


# ---------- chizish ----------
def _cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, max(0, (im.height - h) // 3)
    return im.crop((x, y, x + w, y + h))


def _seg_static(head, num, img, date_txt):
    """Bitta xabar uchun fon, katta rasm va o'ng paneldagi sarlavha."""
    if img:
        bg = _cover(img, W, H).filter(ImageFilter.GaussianBlur(45))
        bg = ImageEnhance.Brightness(bg).enhance(0.32)
    else:
        bg = Image.new('RGB', (W, H), (12, 20, 56))
    CW, CH = 1120, 630
    big = _cover(img, int(CW * 1.2), int(CH * 1.2)) if img else None
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    x0 = 60 + CW + 50 if big else 120
    maxw = W - x0 - 70
    # raqam belgisi
    fN, fD = VO._font(46), VO._font(30)
    d.rounded_rectangle((x0, 110, x0 + 150, 180), 35, fill=RED)
    d.text((x0 + 75, 145), f'{num}/3', font=fN, fill='white', anchor='mm')
    d.text((x0 + 175, 145), date_txt, font=fD, fill=(220, 220, 220), anchor='lm')
    size = 58
    while size > 34:
        fH = VO._font(size)
        lines = VO._wrap(d, head, fH, maxw)
        if len(lines) * size * 1.25 <= 520:
            break
        size -= 4
    y = 230
    for ln in lines[:8]:
        d.text((x0, y), ln, font=fH, fill='white', stroke_width=2, stroke_fill=(0, 0, 0))
        y += size * 1.25
    mask = Image.new('L', (CW, CH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, CW, CH), 26, fill=255)
    return bg, big, (CW, CH, 60, 110), mask, L


def _intro(date_txt):
    bg = Image.new('RGB', (W, H), (10, 16, 44))
    d = ImageDraw.Draw(bg)
    for i in range(H):  # yengil gradient
        c = int(10 + 30 * i / H)
        d.line([(0, i), (W, i)], fill=(c, 16 + c // 3, 44 + c))
    f1, f2, f3 = VO._font(96), VO._font(56), VO._font(40)
    d.text((W / 2, 380), 'ЭНГ ШОВ-ШУВЛИ', font=f1, fill='white', anchor='mm')
    d.rounded_rectangle((W / 2 - 330, 470, W / 2 + 330, 580), 55, fill=RED)
    d.text((W / 2, 525), '3 ХАБАРИ', font=f2, fill='white', anchor='mm')
    d.text((W / 2, 680), date_txt, font=f3, fill=(210, 210, 210), anchor='mm')
    return bg


def build(items, log=print):
    """items: [{'text','img'}] (3 ta). Qaytaradi: (mp4_bytes, [sarlavhalar])."""
    tl = time.gmtime(time.time() + 5 * 3600)
    date_txt = f'{tl.tm_mday}-{UZ_MONTHS[tl.tm_mon - 1]}, {tl.tm_year}'
    d0 = tempfile.mkdtemp()
    # ovozlar
    INTRO = 3.0
    parts, segs, t = [], [], INTRO
    heads = []
    for n, it in enumerate(items, 1):
        head = headline(it['text'])
        heads.append(head)
        speech = VO.speech_from_post(it['text'], limit=int(os.environ.get('YT_LONG_CHARS', '480')))
        audio, words = VO.tts(speech)
        p = f'{d0}/a{n}.mp3'
        open(p, 'wb').write(audio)
        dur = VO._dur(p)
        img = None
        if it.get('img'):
            try:
                img = Image.open(io.BytesIO(_get(it['img']))).convert('RGB')
            except Exception as e:
                log(f'  YouTube katta video: rasm yuklanmadi ({e})')
        st = _seg_static(head, n, img, date_txt)
        segs.append({'t0': t, 't1': t + dur + 0.8, 'words': [[w[0], w[1] + t, w[2] + t] for w in words], 'st': st})
        parts.append((p, t))
        t += dur + 0.8
    total = t + 1.0
    # audio: har bir qism o'z vaqtida
    vo = f'{d0}/voice.wav'
    ins = sum([['-i', p] for p, _ in parts], [])
    fc = ';'.join(f'[{i}:a]adelay={int(s * 1000)}|{int(s * 1000)},loudnorm=I=-16:TP=-1.5[a{i}]' for i, (_, s) in enumerate(parts))
    fc += ';' + ''.join(f'[a{i}]' for i in range(len(parts))) + f'amix=inputs={len(parts)}:normalize=0,apad=whole_dur={total:.2f}[o]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', fc, '-map', '[o]', '-t', f'{total:.2f}', vo], check=True)

    intro = _intro(date_txt)
    fS = VO._font(54)
    chunks = [(s, VO._chunks(s['words'])) for s in segs]

    def frame(tt):
        if tt < INTRO:
            z = 1 + 0.02 * tt
            ww, hh = W / z, H / z
            return intro.resize((W, H), Image.BILINEAR, box=((W - ww) / 2, (H - hh) / 2, (W + ww) / 2, (H + hh) / 2))
        s = next((s for s in segs if s['t0'] <= tt < s['t1']), segs[-1])
        bg, big, (CW, CH, CX, CY), mask, L = s['st']
        fr = bg.copy()
        lt = tt - s['t0']
        if big is not None:
            z = min(1 + 0.006 * lt, 1.2)
            ww, hh = big.width / z, big.height / z
            box = ((big.width - ww) / 2, (big.height - hh) / 2, (big.width + ww) / 2, (big.height + hh) / 2)
            fr.paste(big.resize((CW, CH), Image.BILINEAR, box=box), (CX, CY), mask)
        fr.paste(L, (0, 0), L)
        # pastki yozuv (karaoke)
        cs = next((c for ss, c in chunks if ss is s), [])
        c = next((c for c in cs if c[0][1] - 0.05 <= tt <= c[-1][2] + 0.5), None)
        if c:
            dd = ImageDraw.Draw(fr)
            line = ' '.join(w[0] for w in c)
            tw = dd.textlength(line, font=fS)
            x = (W - tw) / 2
            y = 900
            for w in c:
                col = YELLOW if w[1] <= tt <= w[2] + 0.05 else (255, 255, 255)
                dd.text((x, y), w[0], font=fS, fill=col, stroke_width=4, stroke_fill=(0, 0, 0))
                x += dd.textlength(w[0] + ' ', font=fS)
        # ilg'or chiziq
        dd = ImageDraw.Draw(fr)
        dd.rectangle((0, H - 8, int(W * tt / total), H), fill=RED)
        # o'tish: har qismning boshida 0.35 s qorayishdan chiqish
        if lt < 0.35:
            fr = Image.blend(Image.new('RGB', (W, H)), fr, lt / 0.35)
        return fr

    mu, out = f'{d0}/m.ogg', f'{d0}/o.mp4'
    has_m = VO._music(total, mu)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', vo]
    fc = '[1:a]anull[v]'
    if has_m:
        cmd += ['-stream_loop', '-1', '-i', mu]
        fc += f";[2:a]loudnorm=I=-32:TP=-8,afade=t=in:d=1,afade=t=out:st={total - 2:.2f}:d=2[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]"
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
    return open(out, 'rb').read(), heads


def title_and_desc(heads):
    tl = time.gmtime(time.time() + 5 * 3600)
    title = f'Eng shov-shuvli 3 xabar | {tl.tm_mday}-{LAT_MONTHS[tl.tm_mon - 1]}'
    desc = 'So‘nggi 2 kunning eng muhim va shov-shuvli yangiliklari:\n\n' + '\n'.join(f'{i}. {h}' for i, h in enumerate(heads, 1))
    desc += '\n\n📲 Telegram: t.me/turon_new'
    return title, desc
