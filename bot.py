from core import *
from core import _ts
import instagram as IG
import voice as VO
import youtube as YT
import stockimg as SI
import ytlong as YL
import random

SIGNATURE = "👆 @turon_new  Дунёда ва юртимизда содир бўлаётган энг муҳим воқеалар — бир манзилда!"
import re as _re
COUNTRIES = [
 ('Shimoliy Koreya|North Korea|КНДР', '🇰🇵', 0),
 ('(?<!Shimoliy )(?<!North )\\b(Janubiy Koreya|South Korea|Koreya|Korea)', '🇰🇷', 0),
 ("\\bO[‘'ʻ’`]?zbek|\\bUzbek|Узбек", '🇺🇿', 0),
 ("\\bQozog[‘'ʻ’`]?iston|\\bKazakh|Казах", '🇰🇿', 0),
 ("\\bQirg[‘'ʻ’`]?iz|\\bKyrgyz|Кыргыз|Киргиз", '🇰🇬', 0),
 ('\\bTojik|\\bTajik|Таджик', '🇹🇯', 0),
 ('\\bTurkman|\\bTurkmen|Туркмен', '🇹🇲', 0),
 ("\\bAfg[‘'ʻ’`]?on|\\bAfghan|Афган", '🇦🇫', 0),
 ('\\bRossiya|\\bRussia|\\bKreml|\\bKremlin|Росси', '🇷🇺', 0),
 ('\\bUkrain|Украин', '🇺🇦', 0),
 ('\\bAQSh\\b|\\bAQSH\\b|\\bU\\.S\\.|\\bUS\\b|\\bUSA\\b|США', '🇺🇸', 1),
 ('\\bAmerika|\\bUnited States|\\bWashington|\\bVashington|\\bOq uy|\\bWhite House', '🇺🇸', 0),
 ('\\bXitoy|\\bChina|\\bChinese|\\bBeijing|\\bPekin|Китай', '🇨🇳', 0),
 ('\\bHindiston|\\bIndia\\b|\\bIndian\\b|Инди', '🇮🇳', 0),
 ('\\bPokiston|\\bPakistan|Пакистан', '🇵🇰', 0),
 ('\\bEron|\\bIran|\\bTehron|\\bTehran|Иран', '🇮🇷', 0),
 ('\\bIroq|\\bIraq|Ирак', '🇮🇶', 0),
 ('\\bIsroil|\\bIsrael|Израил', '🇮🇱', 0),
 ("\\bFalastin|\\bPalestin|\\bG[‘'ʻ’`]?azo|\\bGaza\\b|\\bHamas|\\bXamas|Палестин|Газ[аеу]\\b", '🇵🇸', 0),
 ('\\bSuriya|\\bSyria|Сири', '🇸🇾', 0),
 ('\\bLivan|\\bLebanon|\\bHizbulloh|\\bHezbollah|Ливан', '🇱🇧', 0),
 ('\\bSaudiya|\\bSaudi|Саудов', '🇸🇦', 0),
 ('\\bYaman|\\bYemen|\\bHusiy|\\bHouthi|Йемен', '🇾🇪', 0),
 ('\\bTurkiya|\\bTurkey|\\bTürkiye|\\bTurkish|\\bAnqara|\\bAnkara|Турци', '🇹🇷', 0),
 ('\\bMisr|\\bEgypt|Египет', '🇪🇬', 0),
 ('\\bBAA\\b', '🇦🇪', 1),
 ('\\bBirlashgan Arab|\\bUAE\\b|\\bEmirates|\\bAmirlik|ОАЭ', '🇦🇪', 0),
 ('\\bQatar|\\bКатар', '🇶🇦', 0),
 ('\\bQuvayt|\\bKuwait|Кувейт', '🇰🇼', 0),
 ('\\bOzarbayjon|\\bAzerbaijan|Азербайджан', '🇦🇿', 0),
 ('\\bArmaniston|\\bArmenia|Армени', '🇦🇲', 0),
 ('\\bGruziya|Грузи', '🇬🇪', 0),
 ('\\bGermaniya|\\bGermany|\\bGerman\\b|\\bBerlin|Германи', '🇩🇪', 0),
 ('\\bFransiya|\\bFrance|\\bFrench|\\bParij|\\bParis\\b|Франци', '🇫🇷', 0),
 ('\\bBuyuk Britaniya|\\bBritaniya|\\bBritain|\\bBritish|\\bLondon|Британи', '🇬🇧', 0),
 ('\\bUK\\b', '🇬🇧', 1),
 ('\\bItaliya|\\bItaly|\\bItalian|Итали', '🇮🇹', 0),
 ('\\bIspaniya|\\bSpain|\\bSpanish|Испани', '🇪🇸', 0),
 ('\\bPolsha|\\bPoland|\\bPolish|Польш', '🇵🇱', 0),
 ('\\bYaponiya|\\bJapan|Япони', '🇯🇵', 0),
 ('\\bBelarus|Беларус', '🇧🇾', 0),
 ('\\bVenesuela|\\bVenezuela|Венесуэл', '🇻🇪', 0),
 ('\\bBraziliya|\\bBrazil|Бразили', '🇧🇷', 0),
 ('\\bMeksika|\\bMexico|\\bMexican|Мексик', '🇲🇽', 0),
 ('\\bKanada|\\bCanada|\\bCanadian|Канад', '🇨🇦', 0),
 ('\\bAvstraliya|\\bAustralia|Австрали', '🇦🇺', 0),
 ('\\bSudan|Судан', '🇸🇩', 0),
 ('\\bLiviya|\\bLibya|Ливи', '🇱🇾', 0),
 ('\\bSomali|Сомали', '🇸🇴', 0),
 ('\\bEfiopiya|\\bEthiopia|Эфиопи', '🇪🇹', 0),
 ('\\bNigeriya|\\bNigeria|Нигери', '🇳🇬', 0),
 ('\\bKuba\\b|\\bCuba|Куба', '🇨🇺', 0),
 ('\\bMoldova|Молдов', '🇲🇩', 0),
 ('\\bVengriya|\\bHungary|Венгри', '🇭🇺', 0),
 ('\\bRuminiya|\\bRomania|Румыни', '🇷🇴', 0),
 ('\\bSerbiya|\\bSerbia|Серби', '🇷🇸', 0),
 ('\\bGretsiya|\\bGreece|\\bGreek|Греци', '🇬🇷', 0),
 ('\\bNiderland|\\bNetherlands|\\bDutch|Нидерланд', '🇳🇱', 0),
 ('\\bBelgiya|\\bBelgium|Бельги', '🇧🇪', 0),
 ('\\bShveytsariya|\\bSwitzerland|\\bSwiss|Швейцари', '🇨🇭', 0),
 ('\\bShvetsiya|\\bSweden|Швеци', '🇸🇪', 0),
 ('\\bNorvegiya|\\bNorway|Норвеги', '🇳🇴', 0),
 ('\\bFinlyandiya|\\bFinland|Финлянди', '🇫🇮', 0),
 ('\\bDaniya\\b|\\bDenmark|\\bGrenlandiya|\\bGreenland|Дани[яи]', '🇩🇰', 0),
 ("\\bMo[‘'ʻ’`]?g[‘'ʻ’`]?uliston|\\bMongolia|Монголи", '🇲🇳', 0),
 ('\\bIndoneziya|\\bIndonesia|Индонези', '🇮🇩', 0),
 ('\\bVyetnam|\\bVietnam|Вьетнам', '🇻🇳', 0),
 ('\\bTayvan|\\bTaiwan|Тайван', '🇹🇼', 0),
 ('\\bMyanma|Мьянм', '🇲🇲', 0),
 ('\\bBangladesh|Бангладеш', '🇧🇩', 0),
 ('\\bYevropa Ittifoqi|\\bYevroittifoq|\\bEuropean Union|Евросоюз', '🇪🇺', 0),
 ('\\bEU\\b|\\bYI\\b', '🇪🇺', 1),
 ('\\bBMT\\b|\\bUN\\b|ООН', '🇺🇳', 1),
 ('\\bBirlashgan Millatlar|\\bUnited Nations', '🇺🇳', 0),
 ('\\bPutin|\\bMoskva|\\bMoscow|Путин|Москв', '🇷🇺', 0),
 ('\\bTramp|\\bTrump|\\bVens\\b|\\bVance\\b|\\bRubio|Трамп', '🇺🇸', 0),
 ('\\bZelensk|\\bKiyev|\\bKyiv|\\bKiev|Зеленск|Киев', '🇺🇦', 0),
 ('\\bMirziyoyev|Мирзиёев', '🇺🇿', 0),
 ('\\bSi Szinpin|\\bXi Jinping|\\bXi\\b', '🇨🇳', 0),
 ("\\bErdo[‘'ʻ’`]?g[‘'ʻ’`]?an|\\bErdogan|\\bErdoğan|Эрдоган", '🇹🇷', 0),
 ('\\bNetanyax|\\bNetanyah|Нетаньях', '🇮🇱', 0),
 ("\\bTo[‘'ʻ’`]?qayev|\\bTokayev|\\bTokaev|\\bAstana|Токаев", '🇰🇿', 0),
 ('\\bMakron|\\bMacron|Макрон', '🇫🇷', 0),
 ('\\bModi\\b', '🇮🇳', 0),
 ('\\bStarmer|Стармер', '🇬🇧', 0),
 ('\\bMerts\\b|\\bMerz\\b|Мерц', '🇩🇪', 0),
 ('\\bToshkent|\\bTashkent|Ташкент', '🇺🇿', 0),
]
_CP = [(_re.compile(p, 0 if cs else _re.I), f) for p, f, cs in COUNTRIES]

def flags_for(text):
 hits = {}
 for rx, f in _CP:
  m = rx.search(text or '')
  if m and (f not in hits or m.start() < hits[f]):
   hits[f] = m.start()
 return [f for f, _ in sorted(hits.items(), key=lambda x: x[1])][:2]

TOPIC_EMOJI = {'attack': '⚡️', 'war': '⚔️', 'diplomacy': '🤝', 'election': '🗳', 'court': '⚖️', 'economy': '💰', 'space': '🚀', 'disaster': '🚨'}

def iso_flag(code):
 code = (code or '').strip().upper()
 return ''.join(chr(0x1F1E6 + ord(ch) - 65) for ch in code) if len(code) == 2 and code.isalpha() else ''

def add_flags(item):
 if item.get('cyr'):
  fl = [f for f in (iso_flag(c) for c in item.get('countries', [])[:2]) if f]
  if not fl and item.get('tag') == 'ozbekiston':
   fl = ['🇺🇿']
  pre = ''.join(fl) + TOPIC_EMOJI.get(item.get('topic', ''), '')
  if pre:
   item = dict(item)
   item['title'] = pre + ' ' + item['title']
  return item
 fl = flags_for(item['title']) or flags_for(item['summary'][:300])
 if not fl and item.get('tag') == 'ozbekiston':
  fl = ['🇺🇿']
 pre = ''.join(fl) + topic_emoji(item['title'] + ' ' + item['summary'][:200])
 if pre:
  item = dict(item)
  item['title'] = pre + ' ' + item['title']
 return item

APOS = "'‘’ʻʼ`"
_DI = [('o', 'ў'), ('g', 'ғ')]
_MAP = {'a': 'а', 'b': 'б', 'd': 'д', 'f': 'ф', 'g': 'г', 'h': 'ҳ', 'i': 'и', 'j': 'ж', 'k': 'к', 'l': 'л', 'm': 'м', 'n': 'н', 'o': 'о', 'p': 'п', 'q': 'қ', 'r': 'р', 's': 'с', 't': 'т', 'u': 'у', 'v': 'в', 'x': 'х', 'y': 'й', 'z': 'з'}
_PAIRS = {'sh': 'ш', 'ch': 'ч', 'yo': 'ё', 'yu': 'ю', 'ya': 'я', 'ye': 'е'}
VOW = 'aeiouAEIOU'

def _cap(s, upper):
 return s.upper() if upper else s

def _word_cyr(w):
 low = w.lower()
 if re.search('w|c(?!h)|th|ph|@|#|http', low) or not re.search('[a-z]', low):
  return w
 out, i = [], 0
 while i < len(w):
  ch = w[i]
  nxt = w[i + 1] if i + 1 < len(w) else ''
  lc = ch.lower()
  if lc in 'og' and nxt and nxt in APOS:
   out.append(_cap(dict(_DI)[lc], ch.isupper())); i += 2; continue
  pair = (ch + nxt).lower()
  if pair in _PAIRS:
   out.append(_cap(_PAIRS[pair], ch.isupper())); i += 2; continue
  if lc == 'e':
   prev = w[i - 1] if i > 0 else ''
   out.append(_cap('э' if (not prev.isalpha() or prev in VOW) else 'е', ch.isupper())); i += 1; continue
  if ch in APOS:
   out.append('ъ' if i > 0 and w[i - 1].isalpha() else ch); i += 1; continue
  if lc in _MAP:
   out.append(_cap(_MAP[lc], ch.isupper())); i += 1; continue
  out.append(ch); i += 1
 return ''.join(out)

def to_cyrillic(text):
 return re.sub("[A-Za-z" + APOS + "]+", lambda m: _word_cyr(m.group(0)), text or '')

# Ўзбекча тўғри ёзилиши (Газа → Ғазо ва қўшимчалари)
_SUF = r'(?=(?:да|га|ни|нинг|дан|даги|лик|ликлар|ликлардан)?(?![а-яёўқғҳ]))'
UZ_FIX = [(re.compile(r'(?<![а-яёўқғҳА-ЯЁЎҚҒҲ])Газ[ао]' + _SUF), 'Ғазо'), (re.compile(r'(?<![А-ЯЁЎҚҒҲ])ГАЗ[АО](?![А-ЯЁЎҚҒҲ])'), 'ҒАЗО')]
_NB = r'(?<![а-яёўқғҳА-ЯЁЎҚҒҲ])'
# Давлат номлари: тўғри ёзилиши (қўшимчалари сақланади)
UZ_FIX += [(re.compile(_NB + p), r) for p, r in [
 ('Русия', 'Россия'), ('РУСИЯ', 'РОССИЯ'), ('Рассия', 'Россия'),
 ('Кувейт', 'Қувайт'), ('Кувайт', 'Қувайт'), ('КУВЕЙТ', 'ҚУВАЙТ'), ('КУВАЙТ', 'ҚУВАЙТ'),
 ('Ормуз', 'Ҳормуз'), ('Хормуз', 'Ҳормуз'), ('ОРМУЗ', 'ҲОРМУЗ'), ('ХОРМУЗ', 'ҲОРМУЗ'),
 ('Арагчи', 'Ароқчи'), ('Аракчи', 'Ароқчи'), ('Арақчи', 'Ароқчи'), ('Арагчий', 'Ароқчи'), ('Аракчий', 'Ароқчи'), ('Арагхчи', 'Ароқчи'), ('Арагҳчи', 'Ароқчи'),
 ('Хамос', 'Хамас'), ('Ҳамос', 'Хамас'), ('ХАМОС', 'Хамас'), ('ҲАМОС', 'Хамас'), ('Ҳамас', 'Хамас'), ('ХАМАС', 'Хамас'), ('ҲАМАС', 'Хамас'),
 ('Пакистон', 'Покистон'), ('Пакистан', 'Покистон'), ('ПАКИСТОН', 'ПОКИСТОН'), ('ПАКИСТАН', 'ПОКИСТОН'),
 ('Эр-Риёд', 'Ар-Риёд'), ('Эр-Риёз', 'Ар-Риёд'), ('Ар-Риёз', 'Ар-Риёд'), ('Эр Риёд', 'Ар-Риёд'), ('Ҳутий', 'Ҳусий'), ('Хутий', 'Ҳусий'), ('Хусий', 'Ҳусий'), ('Хуситлар', 'Ҳусийлар'), ('Ҳуситлар', 'Ҳусийлар'), ('ҲУТИЙ', 'ҲУСИЙ'), ('ХУТИЙ', 'ҲУСИЙ'),
 ('Ким Чжон Ын', 'Ким Чен Ин'), ('Ким Чен Ын', 'Ким Чен Ин'), ('Ким Чжонг Ын', 'Ким Чен Ин'), ('Ким Жонг Ун', 'Ким Чен Ин'), ('Ким Чжон Ун', 'Ким Чен Ин'), ('Ким Чжонг Ун', 'Ким Чен Ин'), ('Ким Жон Ун', 'Ким Чен Ин'), ('Ким Жонг Ын', 'Ким Чен Ин'), ('Ким Чен Ун', 'Ким Чен Ин'), ('Си Цзинпин', 'Си Цзиньпин'), ('Си Цзинпинг', 'Си Цзиньпин'), ('Си Цзиньпинг', 'Си Цзиньпин'), ('Ши Цзиньпин', 'Си Цзиньпин'), ('Ши Жинпинг', 'Си Цзиньпин'), ('Ши Жинпин', 'Си Цзиньпин'), ('Си Жинпинг', 'Си Цзиньпин'), ('Си Жинпин', 'Си Цзиньпин'), ('Си Сзинпин', 'Си Цзиньпин'), ('Си Сзиньпин', 'Си Цзиньпин'), ('Си Цзин Пин', 'Си Цзиньпин'),
]]

# 30.12: so'z boshidagi Йа/Йу -> Я/Ю (Йаман -> Яман); Йо tegilmaydi (Нью-Йорк, Йоханнесбург)
UZ_FIX += [(re.compile(r'(?<![а-яёўқғҳА-ЯЁЎҚҒҲ-])' + p), r) for p, r in [('Йа', 'Я'), ('йа', 'я'), ('ЙА', 'Я'), ('Йу', 'Ю'), ('йу', 'ю'), ('ЙУ', 'Ю')]]

def uz_fix(s):
 for rx, rep in UZ_FIX:
  s = rx.sub(rep, s or '')
 return s

def cyrillize(item):
 item = _cyrillize(item)
 item['title'] = uz_fix(item['title'])
 item['summary'] = uz_fix(item['summary'])
 return item

def _cyrillize(item):
 item = dict(item)
 if item.get('cyr'):
  # AI ba'zan so'z ichida lotin harflarini aralashtiradi ("тугashi"): faqat aralash so'zlarni tuzatamiz
  mix = lambda s: re.sub(r"[\w'ʻʼ‘’]*[а-яёўқғҳ][\w'ʻʼ‘’]*[a-z][\w'ʻʼ‘’]*|[\w'ʻʼ‘’]*[a-z][\w'ʻʼ‘’]*[а-яёўқғҳ][\w'ʻʼ‘’]*", lambda m: to_cyrillic(m.group(0)), s or '', flags=re.I)
  item['title'] = mix(item['title'])
  item['summary'] = mix(item['summary'])
  return item
 item['summary'] = re.sub(r'\s*\|\s*[^|]{2,40}$', '', item['summary'] or '')
 item['title'] = to_cyrillic(item['title'])
 item['summary'] = to_cyrillic(item['summary'])
 return item

_core_format_post = format_post

_RIVALS = re.compile(r'[^.!?\n>]*(?:uz ?video|gorizont|горизонт|burchak|бурчак|aniq\.uz|аниқ\.уз|уз ?видео)[^.!?\n<]*[.!?]?[ \t]*', re.I)

def _base_format_post(item):
 txt = _core_format_post(item).replace('Bu haqda ', 'Бу ҳақда ').replace(' xabar berdi.', ' хабар берди.')
 # Raqobatchi kanallar (UzVideo, Gorizont, Burchak, Aniq.uz) manba sifatida tilga olinmaydi
 head, _, body = txt.partition('</b>')
 return head + _ + _RIVALS.sub('', body) if _ else _RIVALS.sub('', txt)

def format_post(item):
 item = cyrillize(add_flags(item))
 text = _base_format_post(item) + "\n\n" + SIGNATURE
 for _ in range(10):
  if len(text) <= CAPTION_LIMIT or not item['summary']:
   break
  item = dict(item)
  if '\n\n' in item['summary']:
   item['summary'] = item['summary'].rsplit('\n\n', 1)[0]
  else:
   item['summary'] = shorten(item['summary'], max(40, len(item['summary']) - (len(text) - CAPTION_LIMIT) - 10))
  text = _base_format_post(item) + "\n\n" + SIGNATURE
 return text

def load_state():
 if STATE_FILE.exists():
  ids = json.loads(STATE_FILE.read_text(encoding='utf-8'))
  try:  # qo'lda qo'shilgan belgilar (masalan, saqlanmay qolgan postlar) bir marta qo'shiladi
   extra = json.loads((STATE_FILE.parent / 'seen_extra.json').read_text(encoding='utf-8'))
   have = set(ids)
   ids += [x for x in extra if x not in have]
  except Exception:
   pass
  return (ids, False)
 return ([], True)

def save_state(ids):
 STATE_FILE.write_text(json.dumps(ids[-STATE_LIMIT:], ensure_ascii=False, indent=0), encoding='utf-8')

import html as _html, time as _time, urllib.request as _ur

SOURCE_NAMES.update({'UzVideo': '', 'Gorizont': '', 'Burchak': '', 'Aniq.uz': '', 'RIA Novosti (video)': 'RIA Novosti', 'TASS (video)': 'TASS', 'RBK (video)': 'RBK', 'BBC Russian (video)': 'BBC', 'UNIAN (video)': 'UNIAN', 'TRT World (video)': 'TRT World', 'Anadolu Ajansi (video)': 'Anadolu Ajansi', 'France 24 (video)': 'France 24'})

def parse_tg(data, feed):
 """Ochiq Telegram kanal sahifasidan (t.me/s/...) videoli xabarlar."""
 page = data.decode('utf-8', 'ignore')
 items = []
 for block in page.split('class="tgme_widget_message_wrap')[1:]:
  m = _re.search(r'data-post="([^"]+)"', block)
  v = _re.search(r'<video src="([^"]+)"', block)
  t = _re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', block, _re.S)
  ph = _re.search(r"tgme_widget_message_photo_wrap[^>]*background-image:url\('([^']+)'", block)
  tm = _re.search(r'<time[^>]*datetime="([^"]+)"', block)  # 22.12: eski xabarlarni ajratish uchun
  _tts = _ts(tm.group(1)) if tm else None
  if feed.get('any') and m and t and not v:
   if _re.search(r'реклама|reklama|#ad\b|ҳамкорлик|hamkorlik', t.group(1), _re.I):
    continue
   text = _html.unescape(_re.sub(r'<[^>]+>', '', _re.sub(r'<br\s*/?>', '\n', t.group(1))))
   lines = [l.strip() for l in text.split('\n') if l.strip() and not _re.search(r'подпис|obuna|обуна|subscribe|t\.me/|^@\w+$|👉|➡️', l, _re.I)]
   if lines and len(' '.join(lines)) > 60:
    items.append({'id': f"{feed['name']}::{m.group(1)}", 'title': lines[0][:250], 'summary': ' '.join(lines[1:]), 'link': 'https://t.me/' + m.group(1), 'image': _html.unescape(ph.group(1)) if ph else None, 'video': None, 'source': feed['name'], 'tag': feed.get('tag', ''), 'ts': _tts})
   continue
  if not (m and v and t):
   continue
  text = _html.unescape(_re.sub(r'<[^>]+>', '', _re.sub(r'<br\s*/?>', '\n', t.group(1))))
  lines = [l.strip() for l in text.split('\n') if l.strip() and not _re.search(r'подпис|subscribe|abone|t\.me/|^@\w+$', l, _re.I)]
  if not lines:
   continue
  thumb = _re.search(r"tgme_widget_message_video_thumb\" style=\"background-image:url\('([^']+)'", block)
  items.append({'id': f"{feed['name']}::{m.group(1)}", 'title': lines[0][:250], 'summary': ' '.join(lines[1:]), 'link': 'https://t.me/' + m.group(1), 'image': thumb.group(1) if thumb else None, 'video': _html.unescape(v.group(1)), 'source': feed['name'], 'tag': feed.get('tag', ''), 'ts': _tts})
 return items

def upload_video(token, chat, text, data):
 boundary = '----turonv' + str(int(_time.time() * 1000))
 body = b''
 for k, v in {'chat_id': chat, 'caption': text, 'parse_mode': 'HTML', 'supports_streaming': 'true'}.items():
  body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
 body += f'--{boundary}\r\nContent-Disposition: form-data; name="video"; filename="turon.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode() + data + f'\r\n--{boundary}--\r\n'.encode()
 req = _ur.Request(f'https://api.telegram.org/bot{token}/sendVideo', data=body, headers={'Content-Type': 'multipart/form-data; boundary=' + boundary})
 with _ur.urlopen(req, timeout=120) as r:
  return json.loads(r.read())

_core_send_post = send_post

def edit_to_video(token, chat, mid, text, data):
 """Kanaldagi rasmli postni o'sha xabarning ovozli videosiga almashtiradi (matn o'zgarmaydi)."""
 boundary = '----turone' + str(int(_time.time() * 1000))
 media = json.dumps({'type': 'video', 'media': 'attach://v', 'caption': text, 'parse_mode': 'HTML', 'supports_streaming': True}, ensure_ascii=False)
 body = b''
 for k, v in {'chat_id': chat, 'message_id': str(mid), 'media': media}.items():
  body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
 body += f'--{boundary}\r\nContent-Disposition: form-data; name="v"; filename="turon.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode() + data + f'\r\n--{boundary}--\r\n'.encode()
 req = _ur.Request(f'https://api.telegram.org/bot{token}/editMessageMedia', data=body, headers={'Content-Type': 'multipart/form-data; boundary=' + boundary})
 with _ur.urlopen(req, timeout=120) as r:
  return json.loads(r.read())

def send_post(token, chat, item, text):
 """Video bo'lsa: avval havola orqali, bo'lmasa yuklab olib yuboriladi; aks holda rasm."""
 if item.get('video') and len(text) <= CAPTION_LIMIT:
  try:
   data = fetch(item['video'])
   # Faqat haqiqiy MP4 fayl yuboriladi; buzilgan bo'lsa — rasm bilan
   if data[4:8] != b'ftyp' or len(data) < 100000 or len(data) > 48000000:
    raise ValueError(f'yaroqsiz video ({len(data)} bayt)')
   return upload_video(token, chat, text, data)
  except Exception as e:
   log(f'  Video yuborilmadi, rasm bilan ({e})')
 return _core_send_post(token, chat, dict(item, video=None), text)

# Ozbekistonda taqiqlangan yoki xavfli manbalar: hech qachon joylanmaydi
BLOCKED = _re.compile(r"ozodlik|rferl|rfe/rl|radio free europe|radio liberty|svoboda|свобод|szabad eur|currenttime|настоящее время|meduza|медуза", _re.I)

_STOP = {'билан', 'бўйича', 'учун', 'ҳақида', 'қилди', 'бўлди', 'этди', 'деди', 'дейди', 'айтди', 'ортидан', 'кейин', 'яна', 'янги', 'bilan', 'uchun', 'haqida', 'qildi', 'boldi'}

def _stems(title):
 # Takrorni aniqlash uchun sarlavhadagi so'zlarning boshlanishi (4 harf)
 title = uz_fix(to_cyrillic(title or ''))  # lotin/kirill farqi takrorni yashirmasin
 return {w[:4] for w in _re.findall(r'\w{4,}', (title or '').lower()) if w not in _STOP}

RANK_PROMPT = """You are the chief editor of a popular Uzbek Telegram news channel (like UzVideo) about world events, politics, wars and military affairs.
Rate each headline from 0 to 10 by how important and attention-grabbing (sensational) it is for a broad world-news audience:
POLITICS IS THE TOP PRIORITY of this channel. Prefer the most important and most sensational political news.
10 = major world political event (leaders' summit or talks, war escalation, big attack, major sanctions, nuclear threats, government collapse);
8-9 = important and sensational politics and diplomacy: sharp statements or striking moments between world leaders, key decisions of presidents and governments, big diplomatic moves, major military developments;
6-7 = other significant political, diplomatic or military news; and only the BIGGEST non-political events: plane crashes and major accidents with many deaths, big natural disasters with victims, new weapons or space/military technology tests; striking technology and science breakthroughs (new drones and drone swarms, world speed or tech records, NASA and space missions, breakthrough AI from big labs or agencies, major medical and scientific discoveries) - only the most important and sensational ones;
3-5 = minor or local politics, opinion pieces and analysis, small accidents or disasters, protests and rallies; 0-2 = coups and coup attempts, sports, culture, business, ordinary crime, routine weather, celebrity news, deaths of famous people, travel, history.
OUR AUDIENCE IS IN UZBEKISTAN: add +2 (max 10) to news directly about Uzbekistan, Central Asia (Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan, Afghanistan), Russia/China/Turkey relations with Central Asia, migrants, gas, energy, prices, currency and the economy that affect people in Uzbekistan — our Instagram statistics show these topics get by far the most views and the longest watch time. Distant wars and foreign domestic politics without a link to the region are watched less.
Return ONLY JSON: {"scores": [n1, n2, ...]} with exactly one integer per headline, in order.

Headlines:
%s"""

def ai_rank(items):
 if not ANTHROPIC_KEY or not items:
  return None
 try:
  lines = '\n'.join(f"{i + 1}. {it['title'][:200]}" for i, it in enumerate(items))
  body = json.dumps({'model': AI_MODEL, 'max_tokens': 2000, 'messages': [{'role': 'user', 'content': RANK_PROMPT % lines}]}).encode()
  req = _ur.Request('https://api.anthropic.com/v1/messages', data=body, headers={'x-api-key': ANTHROPIC_KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
  with _ur.urlopen(req, timeout=60) as r:
   out = json.loads(r.read())
  text = ''.join(p.get('text', '') for p in out.get('content', []))
  scores = [int(s) for s in json.loads(text[text.index('{'):text.rindex('}') + 1])['scores']]
  if len(scores) != len(items):
   raise ValueError('soni mos emas')
  log('Baholar: ' + ', '.join(f"{s}:{it['title'][:40]}" for s, it in sorted(zip(scores, items), key=lambda x: -x[0])[:6]))
  return scores
 except Exception as e:
  log(f'  Baholash ishlamadi ({e})')
  return None

# Texnologiya va fan yangiliklari (kuniga 2-3 ta): dronlar, rekordlar, NASA/kosmos, AI, tibbiy kashfiyotlar
TECH = _re.compile(r"(NASA|НАСА|SpaceX|Starship|Blue Origin|Roscosmos|Роскосмос|artificial intelligence|\bAI\b|\bИИ\b|нейросет|искусствен|sun.iy intellekt|сунъий интеллект|robot|робот|quantum|квант|satellite|спутник|йўлдош|yo.ldosh|space|космос|косми|kosmik|orbit|орбит|\bMars\b|Марс|record|рекорд|breakthrough|discover|открыти|кашфиёт|kashfiyot|cancer|саратон|saraton|vaccine|вакцин|swarm|рой |дрон|drone|dron|supercomputer|суперкомпьют|OpenAI|Nvidia|Google|Apple|Tesla|scientist|учён|ученые|olimlar|олимлар|ilm-fan|илм-фан|илмий|ilmiy|scientific|геном|genome|DNA|ДНК)", _re.I)
_NOT_TECH = _re.compile(r"(kill|attack|war\b|урушда|убит|strike|shot down|погиб|атак|удар|сбит|hujum|halok|ҳалок|ҳужум|зарба|zarba|урилди|qurbon|қурбон)", _re.I)

REGION = _re.compile(r"(Ўзбек|Узбек|Uzbek|O.zbek|Тошкент|Ташкент|Tashkent|Марказий Осиё|Центральн\w* Ази|Central Asia|Қозоғ|Казах|Kazakh|Қирғиз|Кыргыз|Киргиз|Kyrgyz|Тожик|Таджик|Tajik|Туркман|Turkmen|Афғон|Афган|Afghan|мигрант|migrant|Жапаров|Тоқаев|Токаев|Мирзиёев|Мирзиеев|Mirziyoyev|Раҳмон|Рахмон)", _re.I)

def is_tech(it):
 t = it.get('title', '')
 return bool(TECH.search(t)) and not _NOT_TECH.search(t)

DUP_PROMPT = """Our news channel already posted these headlines today:
%s

New candidate headline: %s

Is the candidate about the SAME news event as any headline above (even if worded differently, from another angle, or in another language/script)? Also count as SAME any EARLIER stage of an event we already reported (e.g. a welcome ceremony or arrival after we already posted the talks), so the channel never goes back in time. Only a genuinely NEWER development (new attack, new decision, new casualties, results of talks) is NOT the same.
Return ONLY JSON: {"same": true} or {"same": false}"""

def ai_is_dup(title, recent):
 """AI: yangi xabar bugun chiqqan xabarlardan birining takrorimi (boshqacha so'z bilan bo'lsa ham)."""
 if not ANTHROPIC_KEY or not recent:
  return False
 try:
  lines = '\n'.join('- ' + r[:200] for r in recent)
  body = json.dumps({'model': AI_MODEL, 'max_tokens': 1000, 'messages': [{'role': 'user', 'content': DUP_PROMPT % (lines, title[:250])}]}).encode()
  req = _ur.Request('https://api.anthropic.com/v1/messages', data=body, headers={'x-api-key': ANTHROPIC_KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
  with _ur.urlopen(req, timeout=40) as r:
   out = json.loads(r.read())
  text = ''.join(p.get('text', '') for p in out.get('content', []))
  return bool(json.loads(text[text.index('{'):text.rindex('}') + 1]).get('same'))
 except Exception as e:
  log(f'  Takror tekshiruvi ishlamadi ({e})')
  return False

# Ertalab 8:00 va kechqurun 21:00 (Toshkent) — kunning 5 ta eng muhim yangiligi
DIGEST_SLOTS = {21: ('pm', '🌙 Куннинг энг муҳим янгилиги (дайжести)')}  # ertalabki (8:00) o'chirilgan
NUMS = ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣']

DIGEST_PROMPT = """Below are headlines (in Uzbek Cyrillic) that our Telegram news channel posted in the last 12 hours.
Choose the 5 most important world political, war and military stories. Skip duplicates (the same event told twice) and minor news.
For each, write ONE line in Uzbek Cyrillic: the flag emoji(s) of the 1-2 main countries, a space, then one clear sentence of at most 18 words. Use only facts from the headlines.
Order from most to least important. Return ONLY JSON: {"items": ["🇺🇦🇷🇺 ...", "..."]}

Headlines:
%s"""

def ai_digest(titles):
 lines = '\n'.join('- ' + x[:200] for x in titles[-60:])
 body = json.dumps({'model': AI_MODEL, 'max_tokens': 2000, 'messages': [{'role': 'user', 'content': DIGEST_PROMPT % lines}]}).encode()
 req = _ur.Request('https://api.anthropic.com/v1/messages', data=body, headers={'x-api-key': ANTHROPIC_KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
 with _ur.urlopen(req, timeout=60) as r:
  out = json.loads(r.read())
 text = ''.join(p.get('text', '') for p in out.get('content', []))
 items = [str(x).strip() for x in json.loads(text[text.index('{'):text.rindex('}') + 1])['items'] if str(x).strip()]
 return items[:5]

def maybe_digest(token, chat, seen_list):
 now = time.time()
 tl = time.gmtime(now + 5 * 3600)
 for hour, (key, head) in DIGEST_SLOTS.items():
  if not (hour <= tl.tm_hour < hour + 2):
   continue
  tag = 'DIGEST::' + time.strftime('%Y-%m-%d', tl) + '-' + key
  if tag in seen_list or not ANTHROPIC_KEY:
   return
  titles = [s.split('::', 2)[2] for s in seen_list if s.startswith('D::') and now - int(s.split('::')[1]) < 13 * 3600]
  if len(titles) < 5:
   log(f'Dayjest: yangiliklar yetarli emas ({len(titles)})')
   return
  try:
   items = ai_digest(titles)
   if len(items) < 3:
    raise ValueError('kam band')
   text = '<b>' + _html.escape(head) + '</b>\n\n' + '\n\n'.join(NUMS[i] + ' ' + _html.escape(uz_fix(x)) for i, x in enumerate(items)) + '\n\n' + SIGNATURE
   if DRY_RUN:
    log('\n----- DAYJEST -----\n' + text)
   elif len(text) <= CAPTION_LIMIT:
    try:
     api_upload(token, 'sendPhoto', {'chat_id': chat, 'caption': text, 'parse_mode': 'HTML'}, 'turon.jpg', make_card(head.split(' ', 1)[1]))
    except Exception as e:
     log(f'  Dayjest kartochkasi ketmadi ({e})')
     send(token, chat, text)
   else:
    send(token, chat, text)
   seen_list.append(tag)
   save_state(seen_list)
   log('Dayjest joylandi: ' + head)
   # Dayjest Instagram'ga (Reels ham, istoriya ham) chiqmaydi - foydalanuvchi so'rovi, 09.12.2026
   if False and IG.enabled() and not DRY_RUN:
    try:
     dc = IG.digest_story_card(head, [uz_fix(x) for x in items])
     vm = None
     try:
      vm = VO.digest_video([uz_fix(x) for x in items], dc)
     except Exception as e:
      log(f'  Ovozli dayjest bo\'lmadi ({e})')
     if vm:
      try:
       IG.post_reel_mp4(vm, text)
       log('  Dayjest ovozli Reels: joylandi')
      except Exception as e:
       log(f'  Dayjest Reels xato: {e}')
      # Dayjest YouTube'ga chiqmaydi (foydalanuvchi so'rovi)
      IG.post_story_mp4(vm)
     else:
      try:
       IG.post_story_video(dc, 'digest')
      except Exception as e:
       log(f'  Video dayjest bo\'lmadi, rasm bilan ({e})')
       IG.post_story(dc)
     log('  Dayjest istoriyasi: joylandi')
    except Exception as e:
     log(f'  Dayjest istoriyasi xato: {e}')
  except Exception as e:
   log(f'Dayjest ishlamadi ({e})')
  return

# --- Xizmat postlari: 7:00 valyuta kursi, 20:00 ertangi namoz vaqtlari va ob-havo (Toshkent vaqti) ---
CITIES = [('Тошкент', 41.31, 69.28), ('Андижон', 40.78, 72.34), ('Наманган', 41.00, 71.67), ('Фарғона', 40.38, 71.79),
          ('Гулистон', 40.49, 68.78), ('Жиззах', 40.12, 67.84), ('Самарқанд', 39.65, 66.96), ('Навоий', 40.10, 65.37),
          ('Бухоро', 39.77, 64.42), ('Қарши', 38.86, 65.79), ('Термиз', 37.22, 67.28), ('Урганч', 41.55, 60.63), ('Нукус', 42.46, 59.60)]
UZ_DAYS = ['душанба', 'сешанба', 'чоршанба', 'пайшанба', 'жума', 'шанба', 'якшанба']
UZ_MONTHS = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь']

def _wmo(code):
 c = int(code or 0)
 if c == 0: return '☀️'
 if c in (1, 2): return '🌤'
 if c == 3: return '☁️'
 if c in (45, 48): return '🌫'
 if 71 <= c <= 77 or c in (85, 86): return '❄️'
 if 80 <= c <= 82: return '🌦'
 if c >= 95: return '⛈'
 return '🌧'

def _getjson(url):
 return json.loads(fetch(url))

def prayer_weather_text():
 import cards
 now = time.time() + 5 * 3600
 t = time.gmtime(now + 86400)  # ertangi kun (Toshkent)
 day = f"Эртага, {t.tm_mday} {UZ_MONTHS[t.tm_mon - 1]} ({UZ_DAYS[t.tm_wday]})"
 date = f'{t.tm_mday:02d}-{t.tm_mon:02d}-{t.tm_year}'
 rows = []
 for name, lat, lon in CITIES:
  d = _getjson(f'https://api.aladhan.com/v1/timings/{date}?latitude={lat}&longitude={lon}&method=99&methodSettings=15,null,15&school=1&timezonestring=Asia/Tashkent')['data']['timings']
  rows.append((name, [d[k][:5] for k in ('Fajr', 'Sunrise', 'Dhuhr', 'Asr', 'Maghrib', 'Isha')]))
  time.sleep(0.3)
 lat = ','.join(str(c[1]) for c in CITIES)
 lon = ','.join(str(c[2]) for c in CITIES)
 w = _getjson(f'https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max,apparent_temperature_max&wind_speed_unit=ms&timezone=Asia/Tashkent&forecast_days=5')
 lines = ['<b>🕌 ' + day + ': намоз вақтлари ва об-ҳаво</b>', '', '<b>🌤 Вилоятларда эртанги об-ҳаво</b>']
 for (name, _, _), loc in zip(CITIES, w):
  dl = loc['daily']
  lo, hi = round(dl['temperature_2m_min'][1]), round(dl['temperature_2m_max'][1])
  rain = dl['precipitation_probability_max'][1] or 0
  lines.append(f"{_wmo(dl['weather_code'][1])} {name}: {lo:+d}°…{hi:+d}°" + (f' 💧{rain}%' if rain >= 40 else ''))
 lines += ['', '<i>Намоз вақтлари ҳисоб-китоб асосида берилди, расмий жадвалдан 1–3 дақиқа фарқ қилиши мумкин.</i>', '', SIGNATURE]
 tk = w[0]['daily']
 today = dict(code=tk['weather_code'][1], tmax=tk['temperature_2m_max'][1], tmin=tk['temperature_2m_min'][1], rain=tk['precipitation_probability_max'][1] or 0, wind=tk['wind_speed_10m_max'][1] or 0, feel=tk['apparent_temperature_max'][1])
 nxt = [(time.gmtime(now + 86400 * k), tk['weather_code'][k], tk['temperature_2m_max'][k], tk['temperature_2m_min'][k]) for k in (2, 3, 4)]
 imgs = [cards.prayer_card(t, rows[0][0], rows[0][1]), cards.weather_card(t, CITIES[0][0], today, nxt), cards.regions_card(t, rows[1:])]
 return imgs, '\n'.join(lines)

def _num(x, nd=2):
 return f'{x:,.{nd}f}'.replace(',', ' ').replace('.', ',')

def currency_text():
 import cards
 data = {x['Ccy']: x for x in _getjson('https://cbu.uz/uz/arkhiv-kursov-valyut/json/')}
 lines = ['<b>💵 Валюта курслари</b>', f"<i>Ўзбекистон Марказий банки, {data['USD']['Date']}</i>", '']
 vals = {}
 for ccy, flag, name in (('USD', '🇺🇸', 'АҚШ доллари'), ('EUR', '🇪🇺', 'Евро'), ('RUB', '🇷🇺', 'Россия рубли')):
  x = data[ccy]
  rate, diff = float(x['Rate']), float(x['Diff'])
  vals[ccy] = (rate, diff)
  arrow = '🔺' if diff > 0 else ('🔻' if diff < 0 else '▪️')
  lines.append(f"{flag} 1 {name} = <b>{_num(rate)}</b> сўм  {arrow} {'+' if diff > 0 else ''}{_num(diff)}")
 lines += ['', SIGNATURE]
 img = cards.currency_card(time.gmtime(time.time() + 5 * 3600), vals['USD'], vals['EUR'], vals['RUB'], data['USD']['Date'])
 return img, '\n'.join(lines)

def upload_album(token, chat, caption, imgs):
 boundary = '----turona' + str(int(time.time() * 1000))
 media = [{'type': 'photo', 'media': f'attach://p{i}'} for i in range(len(imgs))]
 media[0].update(caption=caption, parse_mode='HTML')
 body = b''
 for k, v in {'chat_id': chat, 'media': json.dumps(media, ensure_ascii=False)}.items():
  body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
 for i, data in enumerate(imgs):
  body += f'--{boundary}\r\nContent-Disposition: form-data; name="p{i}"; filename="p{i}.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + data + b'\r\n'
 body += f'--{boundary}--\r\n'.encode()
 req = _ur.Request(f'https://api.telegram.org/bot{token}/sendMediaGroup', data=body, headers={'Content-Type': 'multipart/form-data; boundary=' + boundary})
 with _ur.urlopen(req, timeout=120) as r:
  return json.loads(r.read())

SERVICE_SLOTS = [('kurs', 7, currency_text)]  # namoz/ob-havo o'chirilgan: ('namoz', 20, prayer_weather_text)

def maybe_services(token, chat, seen_list):
 tl = time.gmtime(time.time() + 5 * 3600)
 for key, hour, make in SERVICE_SLOTS:
  if not (hour <= tl.tm_hour < hour + 2):
   continue
  tag = 'SVC::' + time.strftime('%Y-%m-%d', tl) + '-' + key
  if tag in seen_list:
   continue
  try:
   text = make()
   img = None
   if isinstance(text, tuple):
    img, text = text
   if DRY_RUN:
    log('\n----- ' + key + ' -----\n' + text)
   elif isinstance(img, list):
    upload_album(token, chat, text, img)
   elif img:
    api_upload(token, 'sendPhoto', {'chat_id': chat, 'caption': text, 'parse_mode': 'HTML'}, key + '.jpg', img)
   else:
    api(token, 'sendMessage', {'chat_id': chat, 'text': text, 'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})
   seen_list.append(tag)
   save_state(seen_list)
   log('Xizmat posti joylandi: ' + key)
  except Exception as e:
   log(f'Xizmat posti ishlamadi ({key}): {e}')

HOT = _re.compile(r"(trump|putin|zelensk|xi jinping|netanyahu|khamenei|erdogan|erdoğan|macron|starmer|merz|modi|kim jong|iran|israel|gaza|ukrain|russia|china|taiwan|nato|white house|kremlin|pentagon|nuclear|трамп|путин|зеленск|иран|израил|газа|украин|китай|нато|кремл|ядерн|ilon|tramp|eron|isroil|g'azo|xitoy|rossiya)", _re.I)

def maybe_ytlong(seen_list):
 """YouTube: 2 kunda bir marta ~18:00 da katta video (oxirgi 2 kunning eng shov-shuvli bitta xabari)."""
 tl = time.gmtime(time.time() + 5 * 3600)
 if DRY_RUN or not YT.enabled() or not (18 <= tl.tm_hour < 20):
  return
 last = max([int(s.split('::')[1]) for s in seen_list if s.startswith('YTL::')] or [0])
 if time.time() - last < 64 * 3600:  # 3 kunda bir
  return
 seen_list.append('YTL::' + str(int(time.time())))  # bir urinish (xato bo'lsa ham kredit qayta sarflanmasin)
 save_state(seen_list)
 try:
  posts = YL.recent_posts('turon_new', days=2)
  log(f'YouTube katta video: {len(posts)} ta post topildi')
  if not posts:
   return
  top = YL.pick1(posts, ANTHROPIC_KEY, AI_MODEL, log)
  log('YouTube katta video: ' + YL.headline(top['text']))
  mp4, head = YL.build(top, log)
  title, desc = YL.title_and_desc(head, top['text'])
  _th = YT.thumb_safe(lambda: YL._get(top['img']) if top.get('img') else None, head)
  log(f'YouTube katta video: joylandi ({YT.upload(mp4, title, desc, shorts=False, thumb=_th)})')
 except Exception as e:
  log(f'YouTube katta video xato: {e}')

def run_once():
 token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
 chat = os.environ.get('TELEGRAM_CHANNEL', '')
 if not DRY_RUN and (not token or not chat):
  sys.exit('TELEGRAM_BOT_TOKEN va TELEGRAM_CHANNEL berilmagan.')
 feeds = [f for f in json.loads(FEEDS_FILE.read_text(encoding='utf-8')) if f.get('enabled', True)]
 seen_list, first_run = load_state()
 maybe_digest(token, chat, seen_list)
 maybe_services(token, chat, seen_list)
 maybe_ytlong(seen_list)
 # Har 10 daqiqada ishga tushadi, lekin oxirgi postdan MIN_GAP daqiqa o'tmagan bo'lsa kutadi
 gap = int(os.environ.get('MIN_GAP_MINUTES', '28'))
 last = max([int(s[6:]) for s in seen_list if s.startswith('LAST::')] or [0])
 breaking_only = False
 # Oddiy postlar faqat 06:00-21:00 (Toshkent); kechasi faqat TEZKOR xabarlar
 hour = time.gmtime(time.time() + 5 * 3600).tm_hour
 quiet = not (6 <= hour < 21)
 if time.time() - last < gap * 60 or quiet:
  # Oraliqda faqat juda muhim (TEZKOR) xabarni tekshiradi: 10 daqiqada bir, soatiga ko'pi bilan 1 ta
  lastchk = max([int(s[6:]) for s in seen_list if s.startswith('BRKC::')] or [0])
  lastbrk = max([int(s[5:]) for s in seen_list if s.startswith('BRK::')] or [0])
  if time.time() - lastchk < 600 or time.time() - lastbrk < 3600:
   log(f"Oxirgi postdan {int((time.time() - last) / 60)} daqiqa o'tdi, {gap} daqiqa kutiladi.")
   return
  breaking_only = True
  seen_list.append('BRKC::' + str(int(time.time())))
  log('Tezkor xabar tekshirilmoqda...')
 seen = set(seen_list)
 per_feed = []
 for feed in feeds:
  try:
   items = (parse_tg if feed.get('type') == 'tg' else parse_feed)(fetch(feed['url']), feed)
   items = [i for i in items if is_valid(i) and not BLOCKED.search(i['title'] + ' ' + i['link'] + ' ' + i['source'])]
   for i in items:
    i['featured'] = feed.get('featured', False)
   if not feed.get('all'):
    items = [i for i in items if is_political(i)]
   new = [i for i in items if i['id'] not in seen]
   if not any(s.startswith(feed['name'] + '::') for s in seen):
    seen_list.extend(i['id'] for i in new[1:])
    new = new[:1]
   log(f"{feed['name']}: {len(items)} ta xabar, {len(new)} ta yangi")
   per_feed.append(new)
  except Exception as e:
   log(f"{feed['name']}: o'qib bo'lmadi ({e})")
 # Eng muhim (urush/siyosat) xabarlar birinchi; bir ishga tushishda har saytdan bittadan
 random.shuffle(per_feed)
 cands = [it for lst in per_feed for it in lst[:10]]
 words = {}
 for it in cands:
  for w in set(_re.findall(r'\b[A-Z\u0410-\u042f][a-z\u0430-\u044f]{3,}', it['title'])):
   words.setdefault(w, set()).add(it['source'])
 def hot(it):
  # Shov-shuvli: mashhur yetakchi/davlatlar va ko'p saytlar yozayotgan mavzu
  trend = sum(len(words.get(w, ())) - 1 for w in set(_re.findall(r'\b[A-Z\u0410-\u042f][a-z\u0430-\u044f]{3,}', it['title'])))
  return score(it) + 3 * len(HOT.findall(it['title'])) + min(trend, 8) + (5 if it.get('video') else 0) + (6 if it.get('featured') else 0)
 cands.sort(key=lambda it: ('news.google.com' not in it['link'] or len(it['summary']) >= 150, hot(it)), reverse=True)
 queue, used = [], set()
 for it in cands:
  if it['source'] not in used:
   queue.append(it)
   used.add(it['source'])
 queue += [it for it in cands if it not in queue]
 # Claude eng muhim va shov-shuvli xabarlarni baholaydi (0-10)
 top = queue[:25]
 top += [it for it in queue[25:] if is_tech(it)][:6]  # texnologiya xabarlari ham baholansin
 scores = ai_rank(top)
 if scores:
  for it, s in zip(top, scores):
   # Tanlangan manbalar (masalan FikratOnline tahlillari) qo'shimcha ball oladi
   it['imp'] = s + (3 if it.get('featured') else 0)
  best = sorted([it for it in top if it['imp'] >= 6], key=lambda it: it['imp'], reverse=True)
  if best:
   queue = best
 if not breaking_only:
  # Kuniga 2-3 ta texnologiya/fan xabari: 11:00 va 16:00 dan keyin bittadan kafolatlanadi, ko'pi bilan 3 ta
  _lt = time.gmtime(time.time() + 5 * 3600)
  _day = time.strftime('%Y%m%d', _lt)
  _tm = [s for s in seen_list if s.startswith('TECH::' + _day + '::')]
  if len(_tm) >= 3:
   queue = [it for it in queue if not is_tech(it)]
  else:
   _need = (len(_tm) == 0 and _lt.tm_hour >= 11) or (len(_tm) == 1 and _lt.tm_hour >= 16)
   _gap = not _tm or time.time() - int(_tm[-1].rsplit('::', 1)[1]) > 3 * 3600
   _techs = sorted([it for it in top if is_tech(it) and it.get('imp', 0) >= 6], key=lambda it: it['imp'], reverse=True)  # faqat eng muhim va shov-shuvlilari
   if _need and _gap and _techs:
    log(f"Texnologiya xabari navbati: {_techs[0]['title']}")
    queue = [_techs[0]] + [it for it in queue if it is not _techs[0]]
 if breaking_only:
  queue = [it for it in queue if it.get('imp', 0) - (3 if it.get('featured') else 0) >= 9]
  if not queue:
   log('Tezkor xabar yo\'q.')
   save_state(seen_list)
   return
  for it in queue:
   it['breaking'] = True
 max_posts = 1 if breaking_only else MAX_POSTS_PER_RUN
 # Navbat yo'q: eng muhim va shov-shuvli xabar birinchi chiqadi (AI bahosi bo'yicha)
 posted = 0
 recent = [_stems(s[3:]) for s in seen_list if s.startswith('T::')][-80:]
 for item in queue[:max_posts * 5]:
  if posted >= max_posts:
   break
  try:
   loc = localize(item)
   st = _stems(loc['title'])
   if any(len(st & r) >= 4 and len(st & r) >= 0.5 * min(len(st), len(r)) for r in recent):
    log(f"Takror, o'tkazib yuborildi: {loc['title']}")
    seen_list.append(item['id'])
    continue
   if ai_is_dup(loc['title'], [s.split('::', 2)[2] for s in seen_list if s.startswith('D::') and time.time() - int(s.split('::')[1]) < 20 * 3600][-30:]):
    log(f"Takror (AI), o'tkazib yuborildi: {loc['title']}")
    seen_list.append(item['id'])
    continue
   if item.get('breaking'):
    g = globals()
    old = g['CAPTION_LIMIT']
    g['CAPTION_LIMIT'] = old - 40
    try:
     text = '#Тезкор_Хабар!\n\n' + format_post(loc)
    finally:
     g['CAPTION_LIMIT'] = old
   else:
    text = format_post(loc)
  except Exception as e:
   log(f"Keyinroq: tarjima bo'lmadi, post o'tkazib yuborildi ({e})")
   continue
  if DRY_RUN:
   log('\n----- POST -----\n[media] ' + str(item.get('video') or item.get('image')) + '\n' + text)
  else:
   try:
    # Yangilikda rasm/video bo'lmasa: mavzuga mos erkin rasm (Wikimedia Commons, muallifi ko'rsatiladi)
    if not item.get('video') and not item.get('image'):
     _u = None
     try:
      _u = None if 'news.google.com' in item['link'] else og_image(item['link'])
     except Exception:
      pass
     if _u:
      item['image'] = _u
     else:
      _st = SI.find(item['title'], item.get('summary', ''), ANTHROPIC_KEY, AI_MODEL, log)
      if _st:
       item['image'] = _st['url']
       _cr = '\n\n📷 <i>' + _html.escape(_st['credit']) + '</i>'
       if len(text) + len(_cr) <= CAPTION_LIMIT:
        text = text.replace('\n\n' + SIGNATURE, _cr + '\n\n' + SIGNATURE, 1) if SIGNATURE in text else text + _cr
    _tgr = send_post(token, chat, item, text)
    log(f"Joylandi: {item['title']}")
    if IG.enabled():
     # Instagram tartibi (kuniga): 3 ta Reels (eng shov-shuvli), 3 ta lenta posti, 3 ta istoriya + 21:00 dayjest
     # Yangilikning o'z rasmi/videosi bo'lsa — asli chiqadi, bo'lmasa TURON kartochkasi
     def _quota(tag, limit, gap_h, soon=False, per_half=None):
      day = time.strftime('%Y%m%d', time.gmtime(time.time() + 5 * 3600))
      marks = [s for s in seen_list if s.startswith(tag + '::' + day + '::')]
      if len(marks) >= limit:
       return None
      if per_half:  # tushlikkacha (13:00 gacha) va tushlikdan keyin alohida me'yor
       _am = lambda ts: time.gmtime(ts + 5 * 3600).tm_hour < 13
       now_am = _am(int(time.time()))
       if sum(1 for m in marks if _am(int(m.rsplit('::', 1)[1])) == now_am) >= per_half:
        return None
      now_l = time.time() + 5 * 3600
      last = int(marks[-1].rsplit('::', 1)[1]) if marks else int(now_l // 86400 * 86400 - 5 * 3600 + 6 * 3600)
      since = time.time() - last
      # shov-shuvli bo'lsa oraliq gap_h soat; bo'lmasa ham kunlik me'yor to'lishi uchun gap_h+1 soatdan keyin
      if since < gap_h * 3600 or (not (hot or soon) and since < (gap_h + 1) * 3600):
       return None
      return f'{tag}::{day}::{int(time.time())}'
     _media = {}
     def _vid():
      if 'v' not in _media:
       _media['v'] = None
       if item.get('video'):
        try:
         d = fetch(item['video'])
         if d[4:8] == b'ftyp' and 100000 < len(d) < 95000000:
          _media['v'] = d
        except Exception as e:
         log(f'  IG: video yuklanmadi ({e})')
      return _media['v']
     def _img():
      if 'i' not in _media:
       _media['i'] = None
       try:
        u = item.get('image') or (None if 'news.google.com' in item['link'] else og_image(item['link']))
        if u:
         d = fetch(u)
         if len(d) > 15000:
          _media['i'] = d
       except Exception as e:
        log(f'  IG: rasm yuklanmadi ({e})')
      return _media['i']
     try:
      cl = cyrillize(loc)
      raw = item.get('imp', 0) - (3 if item.get('featured') else 0)
      hot = bool(item.get('breaking')) or raw >= 6
      war = bool(WAR.search(item['title']))
      label = '#ТЕЗКОР_ХАБАР' if item.get('breaking') else ('УРУШ' if war else 'СИЁСАТ')
      mood = 'breaking' if item.get('breaking') else ('war' if war else 'politics')
      reel_done = False
      log(f'  IG: muhimlik={raw}, shov-shuvli={hot}')
      # Kuniga: 4 ta ovozli Reels + 2 ta rasmli lenta posti; istoriya: 2 tasi ovozli video, 1 tasi rasm
      _vm = {}
      def _vmp4():
       if 'm' not in _vm:
        _vm['m'] = None
        try:
         _vm['m'] = VO.news_video(text, cl.get('hook') or cl['title'], label, _img(), video_data=_vid())  # 29.12: asl video + Farrux ovozi
        except Exception as e:
         log(f'  IG: ovozli video bo\'lmadi ({e})')
       return _vm['m']
      def _vlat():  # Instagram uchun lotin yozuvli nusxa (ovoz o'sha; 17.12)
       if 'l' not in _vm:
        _vm['l'] = None
        if _vmp4():
         try:
          _vm['l'] = VO.last_video_latin()
         except Exception as e:
          log(f'  IG: lotin video bo\'lmadi ({e})')
       return _vm['l'] or _vmp4()
      # Instagram statistikasi (12.12.2026): Reels lentadagi rasmdan ~20 barobar ko'p ko'riladi —
      # kuniga 4 ta ovozli Reels: 2 tasi tushlikkacha, 2 tasi tushlikdan keyin; rasmli lenta posti yo'q;
      # O'zbekiston/Markaziy Osiyo yangiligi navbatda oldinda
      _reg = bool(REGION.search(cl['title'] + ' ' + cl.get('summary', '')))
      q = _quota('IGR', 4, 2, soon=_reg, per_half=2)
      if q and _vmp4():
       try:
        IG.post_reel_mp4(_vlat(), text, question=cl.get('question'))
        seen_list.append(q)
        reel_done = True
        log('  Instagram ovozli Reels: joylandi')
        # Telegram: kuniga 1-2 ta ovozli video (rasmli post o'sha videoga almashtiriladi, oraliq kamida 5 soat)
        try:
         _td = time.strftime('%Y%m%d', time.gmtime(time.time() + 5 * 3600))
         _tv = [int(x.rsplit('::', 1)[1]) for x in seen_list if x.startswith('TGV::' + _td + '::')]
         _res = (_tgr or {}).get('result') or {}
         if len(_tv) < 2 and (not _tv or time.time() - max(_tv) >= 5 * 3600) and _res.get('photo') and _res.get('message_id'):
          edit_to_video(token, chat, _res['message_id'], text, _vmp4())
          seen_list.append(f'TGV::{_td}::{int(time.time())}')
          log('  Telegram: post ovozli videoga almashtirildi')
        except Exception as e:
         log(f'  Telegram video xato: {e}')
        # YouTube: 2 kunda 1 ta Shorts (bugun yoki kecha Shorts bo'lmasa)
        _yday = time.strftime('%Y%m%d', time.gmtime(time.time() + 5 * 3600))
        _yest = time.strftime('%Y%m%d', time.gmtime(time.time() + 5 * 3600 - 86400))
        if YT.enabled() and not any(x.startswith('YTS::' + _yday) or x.startswith('YTS::' + _yest) for x in seen_list):
         try:
          seen_list.append('YTS::' + _yday)
          log(f"  YouTube Shorts: joylandi ({YT.upload(VO.last_video_plain(), cl['title'], IG.caption_from(text), thumb=YT.thumb_safe(_img, cl.get('hook') or cl['title'], label, True))})")
         except Exception as e:
          log(f'  YouTube xato: {e}')
       except Exception as e:
        log(f'  Instagram Reels xato: {e}')
      q = None  # rasmli lenta posti o'chirilgan (statistika: o'rtacha 5 kishi ko'radi)
      if q:
       try:
        pc = None
        if _img():
         try:
          pc = IG.photo_feed(_img(), cl['title'], label)
         except Exception as e:
          log(f'  IG: rasmli kartochka bo\'lmadi ({e})')
        if pc:
         IG.post_feed_jpg(pc, text)
        else:
         IG.post(cl['title'], cl['summary'], SOURCE_NAMES.get(loc.get('source', ''), loc.get('source', '')), text, bool(item.get('breaking')), war)
        seen_list.append(q)
        log('  Instagram lenta: joylandi')
       except Exception as e:
        log(f'  Instagram lenta xato: {e}')
      # Istoriya: kuniga 1 ta, kechqurun 19:00-21:00 oralig'ida, ovozli (foydalanuvchi so'rovi, 09.12.2026)
      _tls = time.gmtime(time.time() + 5 * 3600)
      _dys = time.strftime('%Y%m%d', _tls)
      q = (f'IGS::{_dys}::{int(time.time())}' if 19 <= _tls.tm_hour < 21
           and not any(s.startswith('IGS::' + _dys + '::') for s in seen_list) else None)
      if q:
       try:
        _day = time.strftime('%Y%m%d', time.gmtime(time.time() + 5 * 3600))
        _ns = len([s for s in seen_list if s.startswith('IGS::' + _day + '::')])
        _sv = False
        if _ns < 2 and _vmp4():
         try:
          IG.post_story_mp4(_vlat())
          _sv = True
         except Exception as e:
          log(f'  Ovozli istoriya bo\'lmadi ({e})')
        if not _sv:
         sc = None
         if _img():
          try:
           sc = IG.photo_story(_img(), VO.to_latin(cl['title']), VO.to_latin(label))
          except Exception as e:
           log(f'  IG: rasmli istoriya bo\'lmadi ({e})')
         sc = sc or IG.story_card(VO.to_latin(cl['title']), VO.to_latin(label))
         try:
          IG.post_story_video(sc, mood)
         except Exception as e:
          log(f'  Video istoriya bo\'lmadi, rasm bilan ({e})')
          IG.post_story(sc)
        seen_list.append(q)
        log('  Instagram istoriya: joylandi')
       except Exception as e:
        log(f'  Instagram istoriya xato: {e}')
     except Exception as e:
      log(f'  Instagram xato: {e}')
    time.sleep(DELAY_BETWEEN_POSTS)
   except Exception as e:
    log(f'Xato: {e}')
    continue
  seen_list.append(item['id'])
  seen_list.append('T::' + loc['title'])
  seen_list.append('KIND::' + ('war' if WAR.search(item['title']) else 'pol'))
  if is_tech(item) and not breaking_only:
   seen_list.append(f"TECH::{time.strftime('%Y%m%d', time.gmtime(time.time() + 5 * 3600))}::{int(time.time())}")
  seen_list.append(f"D::{int(time.time())}::{loc['title']}")
  recent.append(st)
  posted += 1
 if posted and breaking_only:
  seen_list.append('BRK::' + str(int(time.time())))
 elif posted:
  seen_list.append('LAST::' + str(int(time.time())))
 if first_run:
  for item in queue[MAX_POSTS_PER_RUN:]:
   seen_list.append(item['id'])
 save_state(seen_list)
 log(f'\nTayyor: {posted} ta post joylandi.')
def _git(*a):
 import subprocess
 return subprocess.run(['git'] + list(a), capture_output=True, text=True, timeout=120)

def _code_sig():
 import hashlib
 h = hashlib.md5()
 for f in ('bot.py', 'core.py', 'instagram.py', 'cards.py', 'voice.py', 'youtube.py', 'stockimg.py', 'ytlong.py'):
  try:
   h.update(open(f, 'rb').read())
  except Exception:
   pass
 return h.hexdigest()

def _sync_state():
 """posted.json ni har post'dan keyin GitHub'ga saqlaydi; yangi kod kelganini bildiradi.
 Bot posted.json ning yagona egasi: avval GitHub'dagi eng oxirgi holatga o'tamiz, so'ng o'z ro'yxatimizni yozamiz
 (rebase to'qnashuvi va 'detached HEAD' holatida qolib ketmaslik uchun)."""
 try:
  mine = STATE_FILE.read_text(encoding='utf-8')
  _uf = STATE_FILE.parent / 'voice_usage.json'
  mine_u = _uf.read_text(encoding='utf-8') if _uf.exists() else None
  _git('rebase', '--abort')
  _git('merge', '--abort')
  f = _git('fetch', '-q', 'origin', 'main')
  if f.returncode != 0:
   raise RuntimeError('fetch: ' + (f.stderr or '')[:150])
  _git('checkout', '-q', '-B', 'main', 'origin/main', '--force')
  STATE_FILE.write_text(mine, encoding='utf-8')
  _git('add', 'posted.json')
  if mine_u:
   _uf.write_text(mine_u, encoding='utf-8')
   _git('add', 'voice_usage.json')
  if _git('diff', '--cached', '--quiet').returncode != 0:
   _git('-c', 'user.name=github-actions[bot]', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com', 'commit', '-q', '-m', 'posted.json yangilandi')
   p = _git('push', '-q', 'origin', 'HEAD:main')
   if p.returncode != 0:
    raise RuntimeError('push: ' + (p.stderr or '')[:150])
 except Exception as e:
  log(f'  Holatni saqlab bo\'lmadi ({e})')

def _redispatch():
 """Navbatdagi ishga tushirishni o'zi chaqiradi (GitHub jadvali kechiksa ham uzilmasin)."""
 repo = os.environ.get('GITHUB_REPOSITORY')
 tok = os.environ.get('GITHUB_TOKEN')
 if not (repo and tok):
  return
 try:
  req = urllib.request.Request(f'https://api.github.com/repos/{repo}/actions/workflows/autopost.yml/dispatches',
                               data=json.dumps({'ref': 'main'}).encode(), method='POST',
                               headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json'})
  urllib.request.urlopen(req, timeout=30)
  log('Keyingi ishga tushirish chaqirildi.')
 except Exception as e:
  log(f'Keyingi ishga tushirishni chaqirib bo\'lmadi ({e})')

def main():
 """Bitta ishga tushish LOOP_MINUTES davomida har 2 daqiqada tekshiradi, so'ng o'zini qayta chaqiradi."""
 loop = int(os.environ.get('LOOP_MINUTES', '0'))
 start = time.time()
 sig = _code_sig()
 while True:
  try:
   run_once()
  except Exception as e:
   log(f'Xato: {e}')
   if not loop:
    raise
  try:  # 30.12: Turon Post bot (egasi yuborgan xabar -> Farrux ovozli Reels)
   import postbot
   postbot.check()
  except Exception as e:
   log(f'PostBot: {e}')
  if not loop:
   break
  _sync_state()
  if _code_sig() != sig:
   log('Yangi kod keldi, qayta ishga tushiriladi.')
   break
  if time.time() - start > loop * 60:
   break
  try:  # 02.01: kutish vaqtida Turon Post bot tugmalariga darhol javob beradi
   import postbot
   postbot.wait(120)
  except Exception as e:
   log(f'PostBot: {e}')
   time.sleep(120)
 if loop:
  _redispatch()

if __name__ == '__main__':
 main()
