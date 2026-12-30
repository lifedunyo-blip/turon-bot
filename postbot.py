"""Turon Post bot (30.12.2026): egasi botga yuborgan xabar/havola/video -> Farrux ovozli Reels ->
egasiga ko'rsatiladi -> "Joyla" bosilsa Telegram (@turon_new), Instagram va YouTube'ga joylanadi.
autopost tsiklida har 2 daqiqada check() chaqiriladi (alohida GitHub daqiqasi sarflanmaydi)."""
import os, re, json, time, html, subprocess, tempfile, urllib.request, urllib.parse
import bot as B
import voice as VO
import instagram as IG
import youtube as YT
from core import log, localize, fetch

TOK = os.environ.get('POSTBOT_TOKEN', '').strip()
REL = 'ig-media'          # GitHub release: kutayotgan videolar shu yerda saqlanadi
_OFF = {'v': None}
_OWNER = {'v': None}


def enabled():
    return bool(TOK)


def api(method, params=None):
    data = json.dumps(params or {}).encode()
    req = urllib.request.Request(f'https://api.telegram.org/bot{TOK}/{method}', data=data,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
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


def build(msg):
    text = msg.get('text') or msg.get('caption') or ''
    vid = img = None
    link = ''
    if msg.get('video'):
        vid = _file(msg['video']['file_id'])
    elif (msg.get('document') or {}).get('mime_type', '').startswith('video'):
        vid = _file(msg['document']['file_id'])
    if msg.get('photo'):
        img = _file(msg['photo'][-1]['file_id'])
    um = re.search(r'https?://\S+', text)
    if um:
        link = um.group(0)
        got = _tme(link)
        if got:
            t2, v2, p2 = got
            rest = text.replace(link, '').strip()
            text = rest if len(rest) > 60 else (t2 or rest)
            if not vid and v2:
                vid = fetch(v2)
            if not img and p2:
                img = fetch(p2)
        else:
            text = text.replace(link, '').strip()
    if vid is not None and not (vid[4:8] == b'ftyp' and len(vid) > 50000):
        vid = None
    lines = _clean_lines(text)
    if not lines and not link:
        raise ValueError('матн топилмади')
    item = {'id': 'pb', 'title': (lines[0] if lines else '')[:250], 'summary': ' '.join(lines[1:]),
            # havola bo'lmasa: news.google.com belgisi localize'ga sahifani o'qimaslikni bildiradi
            'link': link if link and 't.me/' not in link else 'https://news.google.com/turon-post', 'source': '', 'tag': ''}
    loc = localize(item)
    loc['source'] = ''
    post = B.format_post(loc)
    cl = B.cyrillize(loc)
    war = bool(B.WAR.search(text) or re.search(r'уруш|ҳужум|ракета|зарба|фронт|қўшин|urush|hujum|raketa|zarba', cl['title'] + ' ' + text, re.I))
    label = 'УРУШ' if war else 'ЯНГИЛИК'
    head = cl.get('hook') or cl['title']
    tg = VO.news_video(post, head, label, img, video_data=vid)
    ig = VO.last_video_latin()
    yt = VO.last_video_plain()
    return {'post': post, 'title': cl['title'], 'question': cl.get('question') or '', 'head': head}, tg, ig, yt


# ---------- Asosiy ----------
def _kb(jid):
    return {'inline_keyboard': [[{'text': '✅ Жойла', 'callback_data': 'ok:' + jid},
                                 {'text': '❌ Бекор', 'callback_data': 'no:' + jid}]]}


def handle_msg(msg):
    chat = msg['chat']['id']
    own = owner()
    if not own and (msg.get('text') or '').startswith('/start'):
        _put('pb_owner.txt', str(chat).encode())
        _OWNER['v'] = chat
        say(chat, 'Салом! Энди сиз ботнинг эгасисиз.\nМенга янгилик матни, t.me ҳаволаси ёки видео юборинг — '
                  'Фаррух овозли Reels тайёрлаб, аввал сизга кўрсатаман.')
        return
    if chat != own:
        say(chat, 'Бу шахсий бот.')
        return
    if (msg.get('text') or '').startswith('/'):
        say(chat, 'Янгилик матни, t.me ҳаволаси ёки видео юборинг.')
        return
    say(chat, '⏳ Қабул қилдим. Видео тайёрланяпти (3–6 дақиқа)…')
    try:
        meta, tg, ig, yt = build(msg)
        jid = str(int(time.time()))
        _put(f'pb_{jid}.json', json.dumps(meta, ensure_ascii=False).encode())
        _put(f'pb_{jid}_tg.mp4', tg)
        _put(f'pb_{jid}_ig.mp4', ig)
        _put(f'pb_{jid}_yt.mp4', yt)
        send_video(chat, ig, f"{meta['title']}\n\nЖойлайми? (Telegram, Instagram, YouTube)", _kb(jid))
        log(f'  PostBot: video tayyor ({jid})')
    except Exception as e:
        log(f'  PostBot xato: {e}')
        say(chat, f'❗ Видео бўлмади: {e}')


def handle_cb(cb):
    chat = cb['message']['chat']['id']
    try:
        api('answerCallbackQuery', {'callback_query_id': cb['id']})
        api('editMessageReplyMarkup', {'chat_id': chat, 'message_id': cb['message']['message_id'],
                                       'reply_markup': {'inline_keyboard': []}})
    except Exception:
        pass
    if chat != owner():
        return
    act, jid = (cb.get('data') or ':').split(':', 1)
    names = [f'pb_{jid}.json', f'pb_{jid}_tg.mp4', f'pb_{jid}_ig.mp4', f'pb_{jid}_yt.mp4']
    if act == 'no':
        for n in names:
            _del(n)
        say(chat, '❌ Бекор қилинди.')
        return
    raw = _get(names[0])
    if not raw:
        say(chat, 'Бу видео топилмади (эскирган ёки аллақачон жойланган).')
        return
    meta = json.loads(raw)
    say(chat, '⏳ Жойлаяпман…')
    res = []
    try:
        r = B.upload_video(os.environ['TELEGRAM_BOT_TOKEN'], os.environ.get('TELEGRAM_CHANNEL', '@turon_new'),
                           meta['post'], _get(names[1]))
        res.append('Telegram ✅' if r.get('ok') else f'Telegram ❌ {r}')
    except Exception as e:
        res.append(f'Telegram ❌ {e}')
    try:
        IG.post_reel_mp4(_get(names[2]), meta['post'], question=meta.get('question'))
        res.append('Instagram ✅')
    except Exception as e:
        res.append(f'Instagram ❌ {e}')
    if YT.enabled():
        try:
            YT.upload(_get(names[3]), meta['title'], IG.caption_from(meta['post']))
            res.append('YouTube ✅')
        except Exception as e:
            res.append(f'YouTube ❌ {e}')
    for n in names:
        _del(n)
    say(chat, '\n'.join(res))
    log('  PostBot: ' + ' | '.join(res))


def check():
    """Yangi xabarlarni oladi va ishlaydi. Xato bo'lsa autopost to'xtamaydi."""
    if not enabled():
        return
    try:
        p = {'timeout': 0, 'allowed_updates': ['message', 'callback_query']}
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


if __name__ == '__main__':
    check()
