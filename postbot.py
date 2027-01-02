"""Turon Post bot (02.01.2027): egasi botga xabar/havola/video yuboradi -> qayerga joylashni tugmalar bilan
belgilaydi (Turon Telegram, Turon Instagram, YouTube, M Tech Telegram, M Tech Instagram) -> "Joyla" ->
hammasi Farrux ovozli Reels bo'lib avtomatik joylanadi. M Tech qismi m-technology-bot'ning manual.yml
ishiga yuboriladi (o'sha repodagi kalitlar bilan). autopost tsiklida har 2 daqiqada check() chaqiriladi."""
import os, re, json, time, html, subprocess, tempfile, urllib.request, urllib.parse
import bot as B
import voice as VO
import instagram as IG
import youtube as YT
from core import log, localize, fetch

# 02.01: kalit ichiga bo'sh joy/boshqa matn aralashib qolsa ham faqat tokenning o'zini olamiz
_m = re.search(r'\d{6,}:[A-Za-z0-9_-]{35}', re.sub(r'\s+', '', os.environ.get('POSTBOT_TOKEN', '')))
TOK = _m.group(0) if _m else ''
REL = 'ig-media'          # GitHub release: kutayotgan videolar shu yerda saqlanadi
# bot: @Turon_avtopost_bot (02.01.2027); kalitlar: POSTBOT_TOKEN, MTECH_DISPATCH_TOKEN
_OFF = {'v': None}
_OWNER = {'v': None}


def enabled():
    return bool(TOK)


def api(method, params=None):
    data = json.dumps(params or {}).encode()
    req = urllib.request.Request(f'https://api.telegram.org/bot{TOK}/{method}', data=data,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())


def send_video(chat, data, caption, markup=None):
    bd = '----pb' + str(int(time.time() * 1000))
    f = {'chat_id': chat, 'caption': caption[:1000], 'supports_streaming': 'true'}
    if markup:
        f['reply_markup'] = json.dumps(markup)
    body = b''
    for k, v in f.items():
        body += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += (f'--{bd}\r\nContent-Disposition: form-data; name="video"; filename="turon.mp4"\r\n'
             'Content-Type: video/mp4\r\n\r\n').encode() + data + f'\r\n--{bd}--\r\n'.encode()
    req = urllib.request.Request(f'https://api.telegram.org/bot{TOK}/sendVideo', data=body,
                                 headers={'Content-Type': 'multipart/form-data; boundary=' + bd})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())


def say(chat, text):
    try:
        api('sendMessage', {'chat_id': chat, 'text': text, 'disable_web_page_preview': True})
    except Exception as e:
        log(f'  PostBot: xabar yuborilmadi ({e})')


# ---------- GitHub release (videolar va holat) ----------
def _gh(*a):
    return subprocess.run(['gh', 'release', *a, '-R', os.environ.get('GITHUB_REPOSITORY', '')],
                          capture_output=True, text=True, timeout=300)


def _put(name, data):
    d = tempfile.mkdtemp()
    p = os.path.join(d, name)
    open(p, 'wb').write(data)
    r = _gh('upload', REL, p, '--clobber')
    if r.returncode:
        raise RuntimeError('release upload: ' + r.stderr[:200])


def _get(name):
    d = tempfile.mkdtemp()
    r = _gh('download', REL, '-p', name, '-D', d)
    if r.returncode:
        return None
    p = os.path.join(d, name)
    return open(p, 'rb').read() if os.path.exists(p) else None


def _del(name):
    _gh('delete-asset', REL, name, '-y')


def owner():
    if _OWNER['v'] is None:
        o = _get('pb_owner.txt')
        _OWNER['v'] = int(o.decode().strip()) if o else 0
    return _OWNER['v']


# ---------- Xabardan yangilik ----------
def _tme(url):
    """t.me/kanal/123 -> (matn, video, rasm)."""
    m = re.search(r't\.me/(?:s/)?([A-Za-z0-9_]+)/(\d+)', url)
    if not m:
        return None
    page = fetch(f'https://t.me/{m.group(1)}/{m.group(2)}?embed=1&mode=tme').decode('utf-8', 'ignore')
    t = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', page, re.S)
    text = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>', '\n', t.group(1)))) if t else ''
    v = re.search(r'<video[^>]+src="([^"]+)"', page)
    ph = re.search(r"tgme_widget_message_photo_wrap[^>]*background-image:url\('([^']+)'", page)
    return text, (html.unescape(v.group(1)) if v else None), (html.unescape(ph.group(1)) if ph else None)


def _file(file_id):
    p = api('getFile', {'file_id': file_id})['result']['file_path']
    return fetch(f'https://api.telegram.org/file/bot{TOK}/{p}')


def _clean_lines(text):
    return [l.strip() for l in (text or '').split('\n') if l.strip() and not re.search(
        r'подпис|obuna|обуна|subscribe|t\.me/|^@\w+$|👉|➡️|👆', l, re.I)]


def parse(msg):
    """Xabardan manba: matn, havola, video/rasm (Telegram fayl id yoki URL)."""
    text = msg.get('text') or msg.get('caption') or ''
    src = {'text': '', 'link': '', 'video_file': None, 'photo_file': None, 'video_url': None, 'image_url': None}
    if msg.get('video'):
        src['video_file'] = msg['video']['file_id']
    elif (msg.get('document') or {}).get('mime_type', '').startswith('video'):
        src['video_file'] = msg['document']['file_id']
    if msg.get('photo'):
        src['photo_file'] = msg['photo'][-1]['file_id']
    um = re.search(r'https?://\S+', text)
    if um:
        link = um.group(0)
        rest = text.replace(link, '').strip()
        got = _tme(link)
        if got:
            t2, v2, p2 = got
            text = rest if len(rest) > 60 else (t2 or rest)
            src['video_url'], src['image_url'] = v2, p2
        else:
            src['link'] = link
            text = rest
    src['text'] = text
    if not _clean_lines(text) and not src['link'] and not (src['video_file'] or src['photo_file'] or src['video_url']):
        raise ValueError('матн топилмади')
    return src


def build(src):
    """Turon uchun: Farrux ovozli video (Telegram kirill, Instagram lotin, YouTube brendsiz)."""
    vid = img = None
    try:
        vid = _file(src['video_file']) if src.get('video_file') else (fetch(src['video_url']) if src.get('video_url') else None)
    except Exception as e:
        log(f'  PostBot: video yuklanmadi ({e})')
    try:
        img = _file(src['photo_file']) if src.get('photo_file') else (fetch(src['image_url']) if src.get('image_url') else None)
    except Exception as e:
        log(f'  PostBot: rasm yuklanmadi ({e})')
    if vid is not None and not (vid[4:8] == b'ftyp' and len(vid) > 50000):
        vid = None
    text, link = src['text'], src.get('link') or ''
    lines = _clean_lines(text)
    item = {'id': 'pb', 'title': (lines[0] if lines else '')[:250], 'summary': ' '.join(lines[1:]),
            # havola bo'lmasa: news.google.com belgisi localize'ga sahifani o'qimaslikni bildiradi
            'link': link or 'https://news.google.com/turon-post', 'source': '', 'tag': ''}
    if src.get('ai') or not lines:  # 02.01: 'AI yozsin' tanlansa (yoki matn bo'lmasa) — qayta yoziladi
        loc = localize(item)
    else:  # 'O'zimniki': matn o'zgarmaydi, faqat imlo (kirillga o'girish, Йаман->Яман)
        loc = dict(item)
    loc['source'] = ''
    post = B.format_post(loc)
    cl = B.cyrillize(loc)
    war = bool(B.WAR.search(text) or re.search(r'уруш|ҳужум|ракета|зарба|фронт|қўшин|urush|hujum|raketa|zarba', cl['title'] + ' ' + text, re.I))
    label = 'УРУШ' if war else 'ЯНГИЛИК'
    head = cl.get('hook') or cl['title']
    if src.get('voice') == 'asl' and vid is not None:  # 02.01: asl ovozi bilan (Farruxsiz)
        tg = ig = yt = IG.video_vertical(vid, max_s=90)
    else:
        tg = VO.news_video(post, head, label, img, video_data=vid)
        ig = VO.last_video_latin()
        yt = VO.last_video_plain()
    return {'post': post, 'title': cl['title'], 'question': cl.get('question') or ''}, tg, ig, yt


# ---------- Asosiy ----------
DESTS = [('tt', 'Турон Telegram'), ('ti', 'Турон Instagram'), ('yt', 'YouTube'),
         ('mt', 'M Tech Telegram'), ('mi', 'M Tech Instagram')]


def _kb(jid, sel, done=(), src=None):
    # 02.01: jo'ylangandan keyin ham menyu qoladi; jo'ylangan joylar '☑️ ... jo'ylandi' bo'lib turadi
    src = src or {}
    asl, ai = src.get('voice') == 'asl', bool(src.get('ai'))  # 02.01: har biri alohida tugma, tanlangani ✅
    top = [[{'text': ('✅ ' if not asl else '') + '🎙 Фаррух овози', 'callback_data': f'v:{jid}:farrux'},
            {'text': ('✅ ' if asl else '') + '🔊 Асл овоз', 'callback_data': f'v:{jid}:asl'}],
           [{'text': ('✅ ' if not ai else '') + '📝 Асл матн', 'callback_data': f'a:{jid}:0'},
            {'text': ('✅ ' if ai else '') + '🤖 AI матни', 'callback_data': f'a:{jid}:1'}]]
    rows = top + [[{'text': f'☑️ {n} — жойланди', 'callback_data': f'd:{jid}:{k}'} if k in done else
             {'text': ('✅ ' if k in sel else '⬜ ') + n, 'callback_data': f't:{jid}:{k}'}] for k, n in DESTS]
    rows.append([{'text': '🚀 Жойла', 'callback_data': 'go:' + jid}, {'text': '❌ Бекор', 'callback_data': 'no:' + jid}])
    return {'inline_keyboard': rows}


def handle_msg(msg):
    chat = msg['chat']['id']
    own = owner()
    if not own and (msg.get('text') or '').startswith('/start'):
        _put('pb_owner.txt', str(chat).encode())
        _OWNER['v'] = chat
        say(chat, 'Салом! Энди сиз ботнинг эгасисиз.\nМенга янгилик матни, t.me ҳаволаси ёки видео юборинг — '
                  'қаерга жойлашни танлайсиз, қолганини ўзим қиламан (ҳаммаси Фаррух овози билан).')
        return
    if chat != own:
        say(chat, 'Бу шахсий бот.')
        return
    if (msg.get('text') or '').startswith('/'):
        say(chat, 'Янгилик матни, t.me ҳаволаси ёки видео юборинг.')
        return
    try:
        src = parse(msg)
    except Exception as e:
        say(chat, f'❗ {e}')
        return
    # 02.01: matnsiz video/rasm kelsa — matnini so'raymiz, keyingi matn shu videoga qo'shiladi
    media = src.get('video_file') or src.get('photo_file') or src.get('video_url')
    pend = _get('pb_pending.json')
    if pend and not media:
        p = json.loads(pend)
        _del('pb_pending.json')
        p['text'] = src['text'] or p.get('text', '')
        p['link'] = src.get('link') or p.get('link', '')
        src = p
    elif media and not _clean_lines(src['text']) and not src['link']:
        _put('pb_pending.json', json.dumps(src, ensure_ascii=False).encode())
        say(chat, '🎬 Видеони қабул қилдим. Энди шу видео ҳақида матн ёзинг (1–3 гап) ёки янгиликнинг ҳаволасини ташланг — кейин жойларни танлайсиз.')
        return
    jid = str(int(time.time()))
    src['sel'] = []
    _put(f'pb_{jid}.json', json.dumps(src, ensure_ascii=False).encode())
    head = (_clean_lines(src['text']) or [src.get('link') or ''])[0][:120]
    api('sendMessage', {'chat_id': chat, 'text': f'📝 {head}\n\nҚаерга жойлаймиз? Белгилаб, «🚀 Жойла» ни босинг.',
                        'reply_markup': _kb(jid, [], (), src)})


def _publish(chat, jid, src, mid=None):
    sel = src.get('sel') or []
    res = []
    if any(k in sel for k in ('tt', 'ti', 'yt')):
        _asl = src.get('voice') == 'asl' and (src.get('video_file') or src.get('video_url'))
        say(chat, '⏳ Турон учун асл овозли видео тайёрланяпти (1–3 дақиқа)…' if _asl else '⏳ Турон учун Фаррух овозли видео тайёрланяпти (3–6 дақиқа)…')
        try:
            meta, tg, ig, yt = build(src)
        except Exception as e:
            meta = None
            res.append(f'Турон ❌ видео бўлмади: {e}')
        if meta and 'tt' in sel:
            try:
                r = B.upload_video(os.environ['TELEGRAM_BOT_TOKEN'], os.environ.get('TELEGRAM_CHANNEL', '@turon_new'), meta['post'], tg)
                res.append('Турон Telegram ✅' if r.get('ok') else f'Турон Telegram ❌ {r}')
            except Exception as e:
                res.append(f'Турон Telegram ❌ {e}')
        if meta and 'ti' in sel:
            try:
                IG.post_reel_mp4(ig, meta['post'], question=meta.get('question'))
                res.append('Турон Instagram ✅')
            except Exception as e:
                res.append(f'Турон Instagram ❌ {e}')
        if meta and 'yt' in sel:
            try:
                if not YT.enabled():
                    raise RuntimeError('YouTube уланмаган')
                YT.upload(yt, meta['title'], IG.caption_from(meta['post']))
                res.append('YouTube ✅')
            except Exception as e:
                res.append(f'YouTube ❌ {e}')
    if any(k in sel for k in ('mt', 'mi')):
        try:
            tok = os.environ.get('MTECH_DISPATCH_TOKEN', '').strip()
            if not tok:
                raise RuntimeError('M Tech калити (MTECH_DISPATCH_TOKEN) қўйилмаган')
            job = dict(src, chat=chat, dests=[k for k in sel if k in ('mt', 'mi')])
            req = urllib.request.Request(
                'https://api.github.com/repos/lifedunyo-blip/m-technology-bot/actions/workflows/manual.yml/dispatches',
                data=json.dumps({'ref': 'main', 'inputs': {'job': json.dumps(job, ensure_ascii=False)}}).encode(), method='POST',
                headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json'})
            urllib.request.urlopen(req, timeout=30)
            res.append('M Tech ⏳ юборилди (натижа алоҳида келади)')
        except Exception as e:
            res.append(f'M Tech ❌ {e}')
    ok = [k for k, n in DESTS if k in sel and any(r.startswith(n) and '✅' in r for r in res)] + [k for k in sel if k in ('mt', 'mi') and any('M Tech ⏳' in r for r in res)]
    src['done'] = list(dict.fromkeys((src.get('done') or []) + ok))
    src['sel'] = []
    _put(f'pb_{jid}.json', json.dumps(src, ensure_ascii=False).encode())
    if mid:
        try:
            api('editMessageReplyMarkup', {'chat_id': chat, 'message_id': mid, 'reply_markup': _kb(jid, [], src['done'], src)})
        except Exception:
            pass
    say(chat, '\n'.join(res) or 'Ҳеч нарса белгиланмади.')
    log('  PostBot: ' + ' | '.join(res))


def handle_cb(cb):
    chat = cb['message']['chat']['id']
    mid = cb['message']['message_id']
    try:
        api('answerCallbackQuery', {'callback_query_id': cb['id']})
    except Exception:
        pass
    if chat != owner():
        return
    parts = (cb.get('data') or '').split(':')
    act, jid = parts[0], parts[1] if len(parts) > 1 else ''
    raw = _get(f'pb_{jid}.json')
    if not raw:
        say(chat, 'Бу хабар топилмади (эскирган ёки аллақачон жойланган).')
        return
    src = json.loads(raw)
    done = src.get('done') or []
    if act == 'd':
        say(chat, 'Бу жойга аллақачон жойланган.')
        return
    if act in ('v', 'a'):
        val = parts[2] if len(parts) > 2 else ''
        if act == 'v':
            src['voice'] = 'asl' if val == 'asl' else 'farrux'
        else:
            src['ai'] = val == '1'
        _put(f'pb_{jid}.json', json.dumps(src, ensure_ascii=False).encode())
        api('editMessageReplyMarkup', {'chat_id': chat, 'message_id': mid, 'reply_markup': _kb(jid, src.get('sel', []), done, src)})
        return
    if act == 't' and len(parts) > 2:
        k = parts[2]
        src['sel'] = [x for x in src.get('sel', []) if x != k] if k in src.get('sel', []) else src.get('sel', []) + [k]
        _put(f'pb_{jid}.json', json.dumps(src, ensure_ascii=False).encode())
        api('editMessageReplyMarkup', {'chat_id': chat, 'message_id': mid, 'reply_markup': _kb(jid, src['sel'], done, src)})
        return
    if act == 'no':
        try:
            api('editMessageReplyMarkup', {'chat_id': chat, 'message_id': mid, 'reply_markup': {'inline_keyboard': []}})
        except Exception:
            pass
        _del(f'pb_{jid}.json')
        say(chat, '❌ Бекор қилинди.')
    elif act == 'go':
        if not src.get('sel'):
            say(chat, 'Ҳеч бўлмаса битта жойни белгиланг.')
            return
        _publish(chat, jid, src, mid)


def check(timeout=0):
    """Yangi xabarlarni oladi va ishlaydi. Xato bo'lsa autopost to'xtamaydi."""
    if not enabled():
        raw = os.environ.get('POSTBOT_TOKEN', '')
        if raw and not _OFF.get('warned'):
            _OFF['warned'] = True  # kalitning o'zini yozmaymiz, faqat shakli
            log(f"  PostBot: kalit noto'g'ri shaklda (uzunligi {len(raw)}, ':' soni {raw.count(':')}, "
                f"bo'sh joy {sum(c.isspace() for c in raw)}, raqam bilan boshlanadi: {raw.strip()[:1].isdigit()})")
        return
    if not _OFF.get('ok'):
        _OFF['ok'] = True
        log('  PostBot: ishga tushdi, egasi: ' + ('bor' if owner() else "yo'q (/start kutilmoqda)"))
    try:
        p = {'timeout': int(timeout), 'allowed_updates': ['message', 'callback_query']}
        if _OFF['v'] is not None:
            p['offset'] = _OFF['v']
        ups = api('getUpdates', p).get('result', [])
        if ups:
            _OFF['v'] = ups[-1]['update_id'] + 1
            api('getUpdates', {'offset': _OFF['v'], 'timeout': 0})  # qabul qilinganini tasdiqlash
        for u in ups:
            try:
                if u.get('callback_query'):
                    handle_cb(u['callback_query'])
                elif u.get('message'):
                    handle_msg(u['message'])
            except Exception as e:
                log(f'  PostBot: {e}')
    except Exception as e:
        log(f'  PostBot tekshiruv xatosi: {e}')


def wait(seconds):
    """autopost tsiklidagi 2 daqiqalik kutish o'rniga: shu vaqt ichida tugma bosilsa darhol javob beradi."""
    end = time.time() + seconds
    if not enabled():
        time.sleep(seconds)
        return
    while time.time() < end - 1:
        t0 = time.time()
        check(timeout=min(25, max(1, end - time.time())))
        if time.time() - t0 < 1:
            time.sleep(2)  # tarmoq xatosida tsikl aylanib ketmasin


if __name__ == '__main__':
    check()
