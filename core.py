# @turon_new avto-post bot (to'liq izohli versiya: README)
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
BASE = Path(__file__).resolve().parent
FEEDS_FILE = BASE / 'feeds.json'
STATE_FILE = BASE / 'posted.json'
MAX_POSTS_PER_RUN = int(os.environ.get('MAX_POSTS_PER_RUN', '5'))
SUMMARY_LEN = 600
STATE_LIMIT = 3000
DELAY_BETWEEN_POSTS = 3
DRY_RUN = os.environ.get('DRY_RUN') == '1'
TRANSLATE_TO = os.environ.get('TRANSLATE_TO', 'uz').strip()
GOOGLE_KEY = os.environ.get('GOOGLE_TRANSLATE_API_KEY', '').strip()
ANTHROPIC_KEY = os.environ.get('ANTHROPIC_API_KEY', '').strip()
AI_MODEL = os.environ.get('AI_MODEL', 'claude-haiku-5-5').strip()
UA = 'Mozilla/5.0 (compatible; TelegramNewsBot/1.0)'
ATOM = '{http://www.w3.org/2005/Atom}'
MEDIA = '{http://search.yahoo.com/mrss/}'
CONTENT = '{http://purl.org/rss/1.0/modules/content/}encoded'
CAPTION_LIMIT = 1024

def log(*a):
 print(*a, flush=True)

def fetch(url):
 req = urllib.request.Request(url, headers={'User-Agent': UA})
 with urllib.request.urlopen(req, timeout=25) as r:
  return r.read()

def clean(text):
 text = re.sub('<[^>]+>', ' ', text or '')
 text = html.unescape(text)
 return re.sub('\\s+', ' ', text).strip()

def clean_title(text):
 return re.sub('\\s+', ' ', html.unescape(text or '')).strip()

def shorten(text, limit=SUMMARY_LEN):
 if len(text) <= limit:
  return text
 cut = text[:limit].rsplit(' ', 1)[0]
 return cut.rstrip(' ,.;:') + '…'

def _parse_gtx(data):
 return ''.join((part[0] for part in data[0] if part and part[0]))

class TranslateError(Exception):
 pass

def _src(text):
 if re.search('[\u0400-\u04ff]', text):
  return 'ru'
 if re.search('[ğıİşŞĞ]', text):
  return 'tr'
 return 'en'

def _tr_gtx(text):
 q = urllib.parse.urlencode({'client': 'gtx', 'sl': 'auto', 'tl': TRANSLATE_TO, 'dt': 't', 'q': text})
 return _parse_gtx(json.loads(fetch('https://translate.googleapis.com/translate_a/single?' + q)))

def _tr_dict(text):
 q = urllib.parse.urlencode({'client': 'dict-chrome-ex', 'sl': 'auto', 'tl': TRANSLATE_TO, 'q': text})
 data = json.loads(fetch('https://clients5.google.com/translate_a/t?' + q))
 x = data[0]
 return x[0] if isinstance(x, list) else x

def _tr_mymemory(text):
 q = urllib.parse.urlencode({'q': text[:480], 'langpair': _src(text) + '|' + TRANSLATE_TO})
 data = json.loads(fetch('https://api.mymemory.translated.net/get?' + q))
 if int(data.get('responseStatus', 0)) != 200:
  raise TranslateError(data.get('responseDetails'))
 return html.unescape(data['responseData']['translatedText'])

def _tr_cloud(text):
 url = 'https://translation.googleapis.com/language/translate/v2?key=' + urllib.parse.quote(GOOGLE_KEY)
 body = urllib.parse.urlencode({'q': text, 'target': TRANSLATE_TO, 'format': 'text'}).encode()
 with urllib.request.urlopen(urllib.request.Request(url, data=body), timeout=25) as r:
  return html.unescape(json.loads(r.read())['data']['translations'][0]['translatedText'])

def translate(text):
 """Bir nechta tarjima xizmatini navbat bilan sinaydi. Hech biri ishlamasa TranslateError."""
 if not TRANSLATE_TO or not text:
  return text
 backends = ([_tr_cloud] if GOOGLE_KEY else []) + [_tr_gtx, _tr_dict, _tr_mymemory]
 last = None
 for rnd in range(3):
  for fn in backends:
   try:
    out = (fn(text) or '').strip()
    if out:
     time.sleep(1)
     return out
   except Exception as e:
    last = f'{fn.__name__}: {e}'
  time.sleep(5 * (rnd + 1))
 raise TranslateError(last)

def translate_pair(title, summary):
 if not summary:
  return translate(title), ''
 out = translate(title + '\n\n' + summary)
 parts = [p.strip() for p in out.split('\n\n', 1)]
 if len(parts) == 2 and parts[0] and parts[1]:
  return parts[0], parts[1]
 return translate(title), translate(summary)

AI_PROMPT = """You are an editor of an Uzbek Telegram news channel about world politics and wars.
Rewrite the news item below in the Uzbek language using CYRILLIC script (use ў, қ, ғ, ҳ).
Style: informative news-channel style, like a professional Uzbek news agency.
Headline: max 14 words, states the main fact clearly (who did what).
Body: 2-4 short paragraphs, 1-2 sentences each, 300-550 characters in total (never more than 600). The first paragraph gives the key fact: who, what, where, when. The next paragraphs give the most important details from the source: names, positions, numbers, places, reasons, quotes, consequences.
If the source text is short, write only one short paragraph with the facts it gives. Do not restate the headline, and never comment on what the report says or does not say. Never write that details are unknown, not given or not reported, and never repeat the headline in other words.
Use ONLY facts present in the source text. Do not add facts, numbers, opinions or speculation. Neutral tone.
Correct Uzbek Cyrillic spelling: ҳарбий, ҳужум, ҳукумат, ҳудуд, Ҳиндистон (Ҳ/ҳ for the Uzbek h sound, Х/х for kh).
Write foreign names in the usual Uzbek Cyrillic form (Трамп, Зеленский, Путин, Эрдоған, Нетаняҳу).
Replace Russian abbreviations with Uzbek words: ВСУ → Украина Қуролли Кучлари, ВС РФ → Россия Қуролли Кучлари, МИД → Ташқи ишлар вазирлиги, СВО → махсус ҳарбий операция.
If a leader or official made an important statement, give its key words as a quote in «» with the speaker, e.g. «...», — деди Зеленский.
If the source lists several statements or demands, the body may be one intro sentence followed by 2-4 lines starting with ▪️.
The last paragraph may briefly explain the background or significance, only if the source text supports it.
Do not mention the outlet that published it (it is added separately).
Also give the ISO 3166 alpha-2 codes of the 1-2 main countries involved (use EU or UN if relevant), and one topic from: attack, war, diplomacy, election, court, economy, space, disaster, other.
Also write "hook": a 3-7 word Uzbek Cyrillic video headline that makes a viewer stop scrolling in the first second — a sharp question or the most striking fact or number from the source (no clickbait lies, no emoji), e.g. «Ўзбекистон газсиз қоладими?» or «Хитой: йилига 100 минг дрон».
And "question": one short Uzbek Cyrillic question to readers about this news that invites them to comment (max 12 words), e.g. «Сизнингча, бу ўзбекистонликларга қандай таъсир қилади?».
Return ONLY JSON: {"title": "...", "body": "paragraph1\\n\\nparagraph2", "countries": ["XX"], "topic": "...", "hook": "...", "question": "..."}

Headline: %s
Text: %s"""

def ai_rewrite(item):
 body = json.dumps({'model': AI_MODEL, 'max_tokens': 3000, 'messages': [{'role': 'user', 'content': AI_PROMPT % (item['title'], shorten(item['summary'], 2500))}]}).encode()
 req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, headers={'x-api-key': ANTHROPIC_KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
 with urllib.request.urlopen(req, timeout=60) as r:
  out = json.loads(r.read())
 text = ''.join(p.get('text', '') for p in out.get('content', []))
 if '{' not in text:
  raise ValueError('javob: %s %s %s' % (out.get('stop_reason'), [p.get('type') for p in out.get('content', [])], text[:120]))
 data = json.loads(text[text.index('{'):text.rindex('}') + 1])
 if not data.get('title'):
  raise ValueError('bo\'sh javob')
 return data

def localize(item):
 item = dict(item)
 if 'news.google.com' in item['link']:
  m = re.search('\\s+[-\u2013\u2014]\\s+([^-\u2013\u2014]{2,40})$', item['title'])
  if m and item.get('tag') == 'urush':
   item['source'] = m.group(1).strip()
  item['title'] = re.sub('\\s+[-\u2013\u2014]\\s+[^-\u2013\u2014]{2,40}$', '', item['title'])
 if item['summary'] and item['title'][:50].lower() in item['summary'].lower():
  item['summary'] = ''
 if len(item['summary']) < 300 and 'news.google.com' not in item['link']:
  desc = clean(page_meta(item['link']).get('desc', ''))
  if len(desc) > len(item['summary']) and item['title'][:50].lower() not in desc.lower()[:60]:
   item['summary'] = desc
 if ANTHROPIC_KEY:
  orig = item['summary']
  try:
   if 'news.google.com' not in item['link']:
    full = page_meta(item['link']).get('body', '')
    if len(full) > len(item['summary']) + 100:
     item['summary'] = full
   d = ai_rewrite(item)
   item.update(title=d['title'].strip(), summary=(d.get('body') or '').strip(), countries=d.get('countries') or [], topic=d.get('topic', ''), cyr=True,
               hook=(d.get('hook') or '').strip(), question=(d.get('question') or '').strip())
   return item
  except Exception as e:
   log(f'  AI ishlamadi, oddiy tarjima ishlatiladi ({e})')
   item['summary'] = orig
 needs = item.get('tag') != 'ozbekiston' or re.search('[\u0400-\u04ff]', item['title'] + item['summary'])
 if needs:
  item['title'], item['summary'] = translate_pair(item['title'], shorten(item['summary']) if item['summary'] != item['title'] else '')
 item['title'] = uz_fix(item['title'])
 item['summary'] = uz_fix(item['summary'])
 return item

UZ_MAP = {'ş': 'sh', 'Ş': 'Sh', 'ç': 'ch', 'Ç': 'Ch', 'ö': 'o‘', 'Ö': 'O‘', 'ğ': 'g‘', 'Ğ': 'G‘', 'ñ': 'ng', 'Ñ': 'Ng'}

def uz_fix(text):
 return ''.join(UZ_MAP.get(ch, ch) for ch in text or '')


def _is_img(url, typ='', medium=''):
 return typ.startswith('image') or medium == 'image' or re.search('\\.(jpe?g|png|webp|gif)(\\?|$)', url or '', re.I)

def find_media(el, raw_html):
 imgs, video = [], None
 for tag in ('content', 'thumbnail'):
  for m in el.iter(MEDIA + tag):
   url = m.get('url')
   if not url:
    continue
   typ, medium = m.get('type', ''), m.get('medium', '')
   if typ.startswith('video') or medium == 'video':
    video = video or url
   elif tag == 'thumbnail' or _is_img(url, typ, medium):
    imgs.append((int(m.get('width') or 0), url))
 for enc in list(el.iter('enclosure')) + [l for l in el.iter(ATOM + 'link') if l.get('rel') == 'enclosure']:
  url, typ = enc.get('url') or enc.get('href'), enc.get('type', '')
  if url and typ.startswith('video'):
   video = video or url
  elif url and _is_img(url, typ):
   imgs.append((0, url))
 if not imgs:
  m = re.search('<img[^>]+src=["\']([^"\']+)', raw_html or '')
  if m:
   imgs.append((0, html.unescape(m.group(1))))
 image = max(imgs, key=lambda x: x[0])[1] if imgs else None
 return image, video

_META = {}

def page_meta(url):
 """Maqola sahifasidan rasm va qisqa tavsif (og:image, og:description)."""
 if url in _META:
  return _META[url]
 meta = {}
 try:
  req = urllib.request.Request(url, headers={'User-Agent': UA})
  with urllib.request.urlopen(req, timeout=20) as r:
   page = r.read(400000).decode('utf-8', 'ignore')
  for key, names in (('image', 'og:image'), ('desc', 'og:description|description|twitter:description')):
   for pat in ('<meta[^>]+(?:property|name)=["\'](?:%s)["\'][^>]+content=["\']([^"\']+)' % names, '<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:%s)["\']' % names):
    m = re.search(pat, page, re.I)
    if m:
     meta[key] = html.unescape(m.group(1)).strip()
     break
  paras = [clean(p) for p in re.findall('<p[^>]*>(.*?)</p>', page, re.S | re.I)]
  meta['body'] = shorten(' '.join(p for p in paras if len(p) > 60 and not re.search('cookie|subscribe|newsletter|javascript|\u00a9|copyright|tahririyat|таҳририят|редакци|guvohnoma|гувоҳнома|свидетельств|muassis|муассис|учредител|nusxa ko|нусха кўчир|email protected|reklama|реклама|barcha huquq|все права|loading|лоадинг', p, re.I)), 2500)
 except Exception as e:
  log(f'  Sahifa o\'qilmadi ({e})')
 _META[url] = meta
 return meta

def og_image(url):
 return page_meta(url).get('image')

POLITICS = re.compile(r"\b(president|prime minister|minister|government|parliament|senate|congress|election|referendum|ceasefire|sanction|diplomat|embassy|ambassador|peace talks|treaty|summit|nato|united nations|security council|kremlin|white house|putin|trump|zelensky|xi jinping|erdogan|netanyahu|khamenei|opposition|coup|protest|tariff|geopolit|cabinet|prezident|mirziyoyev|vazir|hukumat|parlament|oliy majlis|senat|deputat|saylov|sanksiya|muzokara|tashqi ishlar|elchi|bmt|farmon|siyos|davlat rahbari|tashrif|cumhurbaşkan|bakan|hükümet|meclis|seçim|yaptırım|müzakere|zirve|büyükelçi|dışişleri|diplomasi|президент|министр|правительств|парламент|сенат|выбор|санкц|переговор|посол|мид|указ|политик|саммит|визит)", re.I)

WAR = re.compile(r"\b(war|wars|ceasefire|truce|strike|strikes|airstrike|missile|drone|troops|army|military|invasion|offensive|frontline|front line|shelling|bombing|bombard|attack|killed|casualt|hostage|nuclear|weapon|arms|militant|rebel|insurgen|terror|navy|warship|urush|hujum|zarba|raketa|dron|qo.shin|harbiy|armiya|bosqin|o.t ochish|sulh|garov|yadro|qurol|jangari|terror|halok|savaş|saldırı|füze|asker|ordu|ateşkes|terör|insansız hava|SİHA|İHA|bombalı|çatışma|война|войн|удар|ракет|дрон|войск|армия|обстрел|атак|погиб|ядерн|оруж)", re.I)

def is_political(item):
 head = item['title'] + ' ' + item['summary'][:200]
 return bool(POLITICS.search(head) or WAR.search(head))

def score(item):
 """Urush va siyosatga oid xabarlar yuqoriroq ball oladi."""
 t, s = item['title'], item['summary'][:300]
 return 4 * len(WAR.findall(t)) + 2 * len(POLITICS.findall(t)) + len(WAR.findall(s)) + 0.5 * len(POLITICS.findall(s))

MAX_AGE_H = 36  # 22.12: eski (1 yil oldingi) xabarlar chiqmasin

def _ts(s):
 s = (s or '').strip()
 if not s:
  return None
 try:
  import email.utils
  return email.utils.parsedate_to_datetime(s).timestamp()
 except Exception:
  pass
 try:
  import datetime
  d = datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))
  if d.tzinfo is None:
   d = d.replace(tzinfo=datetime.timezone.utc)
  return d.timestamp()
 except Exception:
  return None

def parse_feed(data, feed):
 root = ET.fromstring(data)
 items = []
 for it in root.iter('item'):
  link = (it.findtext('link') or '').strip()
  raw = (it.findtext('description') or '') + (it.findtext(CONTENT) or '')
  image, video = find_media(it, raw)
  items.append({'id': (it.findtext('guid') or link).strip(), 'title': clean_title(it.findtext('title')), 'summary': clean(it.findtext('description')), 'link': link, 'image': image, 'video': video, 'ts': _ts(it.findtext('pubDate') or it.findtext('{http://purl.org/dc/elements/1.1/}date'))})
 for e in root.iter(ATOM + 'entry'):
  link = ''
  for l in e.findall(ATOM + 'link'):
   if l.get('rel', 'alternate') == 'alternate':
    link = l.get('href', '')
    break
  summary = e.findtext(ATOM + 'summary') or e.findtext(ATOM + 'content') or ''
  image, video = find_media(e, (e.findtext(ATOM + 'content') or '') + summary)
  items.append({'id': (e.findtext(ATOM + 'id') or link).strip(), 'title': clean_title(e.findtext(ATOM + 'title')), 'summary': clean(summary), 'link': link.strip(), 'image': image, 'video': video, 'ts': _ts(e.findtext(ATOM + 'published') or e.findtext(ATOM + 'updated'))})
 for i in items:
  i['source'] = feed['name']
  i['tag'] = feed.get('tag', '')
  i['id'] = f"{feed['name']}::{i['id']}"
 return [i for i in items if i['title'] and i['link']]

SOURCE_NAMES = {'AP News': 'AP', 'BBC News': 'BBC', 'France 24 (AFP)': 'AFP', 'RFE/RL': 'Ozodlik radiosi'}

TOPICS = [
 (r"hujum|zarba|portla|otishma|o.q uz|halok|qurbon|dron|attack|strike|explosion|shooting|killed|drone", '⚡️'),
 (r"urush|qo.shin|harbiy|armiya|front|bosqin|war\b|troops|military|invasion", '⚔️'),
 (r"saylov|ovoz ber|referendum|election|vote", '🗳'),
 (r"muzokara|uchrash|tashrif|kelishuv|shartnoma|sammit|talks|summit|agreement|deal\b|visit", '🤝'),
 (r"sud\b|sudi|hibs|qamoq|jinoyat|korrupsiya|court|arrest|sentenced|prison|corruption", '⚖️'),
 (r"iqtisod|narx|dollar|bozor|savdo|tarif|soliq|neft|gaz\b|byudjet|budjet|inflyatsiya|economy|trade|oil|market|tariff|inflation", '💰'),
 (r"kosmos|kosmik|sun.iy yo.ldosh|nasa|space|satellite", '🚀'),
 (r"zilzila|yong.in|toshqin|bo.ron|favqulodda|earthquake|wildfire|flood|storm", '🚨'),
]
_TOPICS = [(re.compile(p, re.I), e) for p, e in TOPICS]

def topic_emoji(text):
 for rx, e in _TOPICS:
  if rx.search(text or ''):
   return e
 return ''

def paragraphs(text, per=2):
 if '\n\n' in (text or ''):
  return text.strip()
 sents = [s for s in re.split(r'(?<=[.!?…])\s+', (text or '').strip()) if s]
 return '\n\n'.join(' '.join(sents[i:i + per]) for i in range(0, len(sents), per))

def is_valid(item):
 title = item['title']
 if item.get('ts') and time.time() - item['ts'] > MAX_AGE_H * 3600:
  return False
 if 'news.google.com' in item['link']:
  title = re.sub('\\s+[-\u2013\u2014]\\s+[^-\u2013\u2014]{2,40}$', '', title)
 return len(title.strip(' -\u2013\u2014')) >= 15

def format_post(item):
 parts = [f"<b>{html.escape(item['title'], quote=False)}</b>"]
 if item['summary'] and item['summary'] != item['title']:
  parts.append(html.escape(paragraphs(shorten(item['summary'])), quote=False))
 src = SOURCE_NAMES.get(item.get('source', ''), item.get('source', ''))
 if src:
  parts.append(f"Bu haqda {html.escape(src, quote=False)} xabar berdi.")
 return '\n\n'.join(parts)

def api(token, method, params):
 url = f'https://api.telegram.org/bot{token}/{method}'
 body = urllib.parse.urlencode(params).encode()
 for attempt in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(url, data=body), timeout=60) as r:
    return json.loads(r.read())
  except urllib.error.HTTPError as e:
   info = json.loads(e.read() or b'{}')
   wait = info.get('parameters', {}).get('retry_after')
   if e.code == 429 and wait:
    log(f"  Telegram kutishni so'radi: {wait} s")
    time.sleep(wait + 1)
    continue
   raise RuntimeError(f"Telegram xatosi {e.code}: {info.get('description')}")
 raise RuntimeError("Telegramga yuborib bo'lmadi")

def send(token, chat, text):
 return api(token, 'sendMessage', {'chat_id': chat, 'text': text, 'parse_mode': 'HTML', 'disable_web_page_preview': 'false'})

import io, textwrap

FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_REG = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'

def _font(path, size):
 from PIL import ImageFont
 try:
  return ImageFont.truetype(path, size)
 except Exception:
  return ImageFont.load_default(size)

def make_card(title):
 """Rasmi yo'q xabar uchun 1280x720 yangilik kartochkasi (JPEG bytes)."""
 from PIL import Image, ImageDraw
 W, H = 1280, 720
 title = re.sub('[^\u0000-\uffff]', '', title or '')
 title = re.sub('[\u2600-\u27bf\ufe0f]', '', title).strip()
 img = Image.new('RGB', (W, H))
 d = ImageDraw.Draw(img)
 for y in range(H):
  t = y / H
  d.line([(0, y), (W, y)], fill=(int(12 + 18 * t), int(24 + 20 * t), int(54 + 40 * t)))
 for x in range(0, W + 300, 48):
  d.line([(x, 0), (x - 300, H)], fill=(22, 36, 74), width=1)
 d.rectangle([0, 0, W, 10], fill=(200, 30, 45))
 lf = _font(FONT_BOLD, 36)
 lw = d.textbbox((0, 0), 'TURON NEW', font=lf)[2]
 d.rectangle([70, 70, 110 + lw, 128], fill=(200, 30, 45))
 d.text((90, 78), 'TURON NEW', font=lf, fill='white')
 size = 64
 while size > 34:
  f = _font(FONT_BOLD, size)
  width = max(10, int(1120 / (size * 0.58)))
  lines = textwrap.wrap(title, width=width)
  if len(lines) * size * 1.25 <= 400:
   break
  size -= 4
 lines = lines[:6]
 y = 190 + (400 - len(lines) * size * 1.25) / 2
 for ln in lines:
  d.text((70, y), ln, font=f, fill='white')
  y += size * 1.25
 d.rectangle([70, 630, 1210, 632], fill=(200, 30, 45))
 d.text((70, 648), '@turon_new', font=_font(FONT_BOLD, 30), fill=(230, 230, 240))
 d.text((W - 70, 652), 'Дунё ва Ўзбекистон янгиликлари', font=_font(FONT_REG, 26), fill=(170, 180, 205), anchor='ra')
 buf = io.BytesIO()
 img.save(buf, 'JPEG', quality=88)
 return buf.getvalue()

def api_upload(token, method, fields, fname, data):
 boundary = '----turon' + str(int(time.time() * 1000))
 body = b''
 for k, v in fields.items():
  body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
 body += f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{fname}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + data + f'\r\n--{boundary}--\r\n'.encode()
 req = urllib.request.Request(f'https://api.telegram.org/bot{token}/{method}', data=body, headers={'Content-Type': 'multipart/form-data; boundary=' + boundary})
 try:
  with urllib.request.urlopen(req, timeout=60) as r:
   return json.loads(r.read())
 except urllib.error.HTTPError as e:
  raise RuntimeError(f"Telegram xatosi {e.code}: {e.read()[:200]}")

def send_post(token, chat, item, text):
 """Avval video yoki rasm, uning tagida matn. Rasm bo'lmasa — yangilik kartochkasi."""
 if len(text) <= CAPTION_LIMIT:
  if item.get('video'):
   try:
    return api(token, 'sendVideo', {'chat_id': chat, 'video': item['video'], 'caption': text, 'parse_mode': 'HTML'})
   except Exception as e:
    log(f'  Video yuborilmadi, rasm bilan urinib ko\'ramiz ({e})')
  image = item.get('image') or (None if 'news.google.com' in item['link'] else og_image(item['link']))
  if image:
   try:
    return api(token, 'sendPhoto', {'chat_id': chat, 'photo': image, 'caption': text, 'parse_mode': 'HTML'})
   except Exception as e:
    log(f'  Rasm yuborilmadi, kartochka yasaladi ({e})')
  try:
   m = re.search('<b>(.*?)</b>', text, re.S)
   title = html.unescape(m.group(1)) if m else item['title']
   return api_upload(token, 'sendPhoto', {'chat_id': chat, 'caption': text, 'parse_mode': 'HTML'}, 'turon.jpg', make_card(title))
  except Exception as e:
   log(f'  Kartochka yuborilmadi, matn yuboriladi ({e})')
 return send(token, chat, text)
