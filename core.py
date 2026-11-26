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
SUMMARY_LEN = 220
STATE_LIMIT = 3000
DELAY_BETWEEN_POSTS = 3
DRY_RUN = os.environ.get('DRY_RUN') == '1'
TRANSLATE_TO = os.environ.get('TRANSLATE_TO', 'uz').strip()
GOOGLE_KEY = os.environ.get('GOOGLE_TRANSLATE_API_KEY', '').strip()
UA = 'Mozilla/5.0 (compatible; TelegramNewsBot/1.0)'
ATOM = '{http://www.w3.org/2005/Atom}'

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

def translate(text):
 if not TRANSLATE_TO or not text:
  return text
 try:
  if GOOGLE_KEY:
   url = 'https://translation.googleapis.com/language/translate/v2?key=' + urllib.parse.quote(GOOGLE_KEY)
   body = urllib.parse.urlencode({'q': text, 'target': TRANSLATE_TO, 'format': 'text'}).encode()
   with urllib.request.urlopen(urllib.request.Request(url, data=body), timeout=25) as r:
    return html.unescape(json.loads(r.read())['data']['translations'][0]['translatedText'])
  q = urllib.parse.urlencode({'client': 'gtx', 'sl': 'auto', 'tl': TRANSLATE_TO, 'dt': 't', 'q': text})
  out = _parse_gtx(json.loads(fetch('https://translate.googleapis.com/translate_a/single?' + q)))
  return out.strip() or text
 except Exception as e:
  log(f'  Tarjima ishlamadi, asl matn qoldirildi ({e})')
  return text

def localize(item):
 item = dict(item)
 item['title'] = translate(item['title'])
 if item['summary'] and item['summary'] != item['title']:
  item['summary'] = translate(shorten(item['summary']))
 return item

def parse_feed(data, feed):
 root = ET.fromstring(data)
 items = []
 for it in root.iter('item'):
  link = (it.findtext('link') or '').strip()
  items.append({'id': (it.findtext('guid') or link).strip(), 'title': clean_title(it.findtext('title')), 'summary': clean(it.findtext('description')), 'link': link})
 for e in root.iter(ATOM + 'entry'):
  link = ''
  for l in e.findall(ATOM + 'link'):
   if l.get('rel', 'alternate') == 'alternate':
    link = l.get('href', '')
    break
  summary = e.findtext(ATOM + 'summary') or e.findtext(ATOM + 'content') or ''
  items.append({'id': (e.findtext(ATOM + 'id') or link).strip(), 'title': clean_title(e.findtext(ATOM + 'title')), 'summary': clean(summary), 'link': link.strip()})
 for i in items:
  i['source'] = feed['name']
  i['tag'] = feed.get('tag', '')
  i['id'] = f"{feed['name']}::{i['id']}"
 return [i for i in items if i['title'] and i['link']]

def format_post(item):
 parts = [f"<b>{html.escape(item['title'])}</b>"]
 if item['summary'] and item['summary'] != item['title']:
  parts.append(html.escape(shorten(item['summary'])))
 link = html.escape(item['link'], quote=True)
 parts.append(f'''🔗 Batafsil: <a href="{link}">{html.escape(item['source'])}</a>''')
 if item['tag']:
  parts.append('#' + item['tag'])
 return '\n\n'.join(parts)

def send(token, chat, text):
 url = f'https://api.telegram.org/bot{token}/sendMessage'
 body = urllib.parse.urlencode({'chat_id': chat, 'text': text, 'parse_mode': 'HTML', 'disable_web_page_preview': 'false'}).encode()
 for attempt in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(url, data=body), timeout=25) as r:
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

