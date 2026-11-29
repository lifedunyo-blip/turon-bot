"""Xizmat postlari uchun rasmlar: valyuta kursi, ob-havo, namoz vaqtlari (TURON uslubi)."""
import io, math, os
from PIL import Image, ImageDraw, ImageFont

D = '/usr/share/fonts/truetype/dejavu/'
def _f(name, size):
    for n in (name, 'DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(D + n, size)
        except Exception:
            pass
    return ImageFont.load_default()
BIG = lambda s: _f('DejaVuSansCondensed-Bold.ttf', s)
BOLD = lambda s: _f('DejaVuSans-Bold.ttf', s)
REG = lambda s: _f('DejaVuSans.ttf', s)

GOLD = (236, 196, 106)
WHITE = (255, 255, 255)
MUTED = (165, 176, 210)
GREEN = (110, 214, 150)
RED = (240, 110, 110)
BOX = (28, 40, 96)
LINE = (98, 100, 120)
MONTHS = ['ЯНВАРЬ', 'ФЕВРАЛЬ', 'МАРТ', 'АПРЕЛЬ', 'МАЙ', 'ИЮНЬ', 'ИЮЛЬ', 'АВГУСТ', 'СЕНТЯБРЬ', 'ОКТЯБРЬ', 'НОЯБРЬ', 'ДЕКАБРЬ']
DAYS = ['ДУШАНБА', 'СЕШАНБА', 'ЧОРШАНБА', 'ПАЙШАНБА', 'ЖУМА', 'ШАНБА', 'ЯКШАНБА']
SHORT_M = ['ЯНВ', 'ФЕВ', 'МАР', 'АПР', 'МАЙ', 'ИЮН', 'ИЮЛ', 'АВГ', 'СЕН', 'ОКТ', 'НОЯ', 'ДЕК']
SHORT_D = ['ДУШ', 'СЕШ', 'ЧОР', 'ПАЙ', 'ЖУМ', 'ШАН', 'ЯКШ']

def _star(d, cx, cy, r, fill):
    pts = []
    for i in range(16):
        a = math.pi / 8 * i
        rr = r if i % 2 == 0 else r * 0.55
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, outline=fill)

def _canvas(W, H):
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(22 - 8 * t), int(36 - 12 * t), int(96 - 36 * t)))
    for yy in range(-20, H + 60, 64):
        for xx in range(-20 + (32 if (yy // 64) % 2 else 0), W + 60, 64):
            _star(d, xx, yy, 18, (40, 54, 112))
    return img, d

def _sq(img, xy, text, size, anchor='mm', fill=WHITE, k=0.78):
    """Ingichka (siqilgan) katta raqamlar."""
    f = BIG(size)
    tmp = ImageDraw.Draw(img)
    l, t, r, b = tmp.textbbox((0, 0), text, font=f)
    w, h = r - l, b - t
    lay = Image.new('L', (w + 4, h + 4), 0)
    ImageDraw.Draw(lay).text((2 - l, 2 - t), text, font=f, fill=255)
    nw = max(1, int(lay.width * k))
    lay = lay.resize((nw, lay.height), Image.LANCZOS)
    x, y = xy
    if anchor[0] == 'm': x -= nw / 2
    elif anchor[0] == 'r': x -= nw
    if anchor[1] == 'm': y -= lay.height / 2
    elif anchor[1] in 'bd': y -= lay.height
    img.paste(Image.new('RGB', lay.size, fill), (int(x), int(y)), lay)

def _box(d, xy, r=26):
    d.rounded_rectangle(xy, r, fill=BOX, outline=LINE, width=2)

def _header(d, W, label, tm):
    d.text((60, 40), label, font=BOLD(26), fill=GOLD, spacing=4)
    date = f'{tm.tm_mday}-{MONTHS[tm.tm_mon - 1]}'
    f = BOLD(82)
    d.text((56, 74), date, font=f, fill=WHITE)
    w = d.textbbox((56, 74), date, font=f)[2]
    d.text((w + 22, 112), str(tm.tm_year), font=BOLD(40), fill=GOLD)
    d.text((W - 60, 112), DAYS[tm.tm_wday], font=BOLD(30), fill=WHITE, anchor='ra')

def _footer(d, W, y, text):
    d.rounded_rectangle([56, y, W - 56, y + 64], 18, fill=(22, 32, 80), outline=LINE, width=2)
    d.text((86, y + 32), '@turon_new', font=BOLD(26), fill=GOLD, anchor='lm')
    d.text((W - 86, y + 32), text, font=REG(22), fill=MUTED, anchor='rm')

def _out(img):
    b = io.BytesIO()
    img.save(b, 'JPEG', quality=92)
    return b.getvalue()

def _fmt(x):
    return f'{x:,.2f}'.replace(',', ' ')

def _diff(d, xy, v, size, anchor='la'):
    col = GREEN if v > 0 else (RED if v < 0 else MUTED)
    sym = '▲' if v > 0 else ('▼' if v < 0 else '■')
    d.text(xy, f'{sym} {abs(v):.2f}', font=BOLD(size), fill=col, anchor=anchor)

# ---------- VALYUTA ----------
def currency_card(tm, usd, eur, rub, valid_date):
    """usd/eur/rub = (kurs, farq)"""
    W, H = 1080, 1010
    img, d = _canvas(W, H)
    _header(d, W, 'В А Л Ю Т А   К У Р С И', tm)
    _box(d, [56, 200, W - 56, 610])
    d.text((96, 236), '1 АҚШ ДОЛЛАРИ', font=BOLD(34), fill=WHITE)
    d.rounded_rectangle([W - 200, 228, W - 96, 280], 26, fill=GOLD)
    d.text((W - 148, 254), 'USD', font=BOLD(28), fill=(20, 28, 60), anchor='mm')
    _sq(img, (W // 2, 410), _fmt(usd[0]), 210)
    d.text((96, 560), 'сўм', font=BOLD(40), fill=MUTED, anchor='lm')
    _diff(d, (W - 96, 560), usd[1], 34, 'rm')
    for i, (name, code, (rate, diff)) in enumerate((('1 ЕВРО', 'EUR', eur), ('1 РОССИЯ РУБЛИ', 'RUB', rub))):
        x0 = 56 + i * 496
        _box(d, [x0, 630, x0 + 472, 840])
        d.text((x0 + 32, 662), name, font=BOLD(24), fill=GOLD)
        _sq(img, (x0 + 32, 740), _fmt(rate), 100, 'lm')
        _diff(d, (x0 + 32, 806), diff, 24, 'lm')
        d.text((x0 + 440, 806), 'сўм', font=REG(24), fill=MUTED, anchor='rm')
    _footer(d, W, 868, f'Марказий банк · {valid_date} дан амал қилади')
    return _out(img)

# ---------- OB-HAVO ----------
COND = [((0,), 'Очиқ ҳаво'), ((1, 2), 'Қисман булутли'), ((3,), 'Булутли'), ((45, 48), 'Туман'),
        (tuple(range(51, 68)), 'Ёмғир'), (tuple(range(71, 78)) + (85, 86), 'Қор'), ((80, 81, 82), 'Жала'), (tuple(range(95, 100)), 'Момақалдироқ')]

def cond_name(c):
    for codes, n in COND:
        if int(c) in codes:
            return n
    return 'Булутли'

def _icon(d, cx, cy, s, code):
    c = int(code)
    cloud = (238, 232, 220)
    def sun(x, y, r):
        for k in range(8):
            a = math.pi / 4 * k
            d.line([(x + r * 1.25 * math.cos(a), y + r * 1.25 * math.sin(a)), (x + r * 1.6 * math.cos(a), y + r * 1.6 * math.sin(a))], fill=GOLD, width=max(2, int(r / 6)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=GOLD)
    def cl(x, y, k):
        d.ellipse([x - 1.0 * k, y - 0.35 * k, x - 0.2 * k, y + 0.45 * k], fill=cloud)
        d.ellipse([x - 0.55 * k, y - 0.75 * k, x + 0.35 * k, y + 0.25 * k], fill=cloud)
        d.ellipse([x + 0.05 * k, y - 0.45 * k, x + 0.95 * k, y + 0.45 * k], fill=cloud)
        d.rounded_rectangle([x - 1.0 * k, y, x + 0.95 * k, y + 0.45 * k], int(0.22 * k), fill=cloud)
    if c == 0:
        sun(cx, cy, s * 0.55)
        return
    if c in (1, 2):
        sun(cx + s * 0.35, cy - s * 0.3, s * 0.38)
    if c in (45, 48):
        for k in range(4):
            d.rounded_rectangle([cx - s, cy - s * 0.5 + k * s * 0.32, cx + s, cy - s * 0.38 + k * s * 0.32], 6, fill=cloud)
        return
    cl(cx, cy - (s * 0.15 if c >= 51 else 0), s)
    if 51 <= c <= 67 or 80 <= c <= 82 or c >= 95:
        for k in range(3):
            x = cx - s * 0.5 + k * s * 0.5
            d.line([(x, cy + s * 0.5), (x - s * 0.12, cy + s * 0.8)], fill=(120, 180, 255), width=max(3, int(s / 12)))
    if 71 <= c <= 77 or c in (85, 86):
        for k in range(3):
            x = cx - s * 0.5 + k * s * 0.5
            d.ellipse([x - 6, cy + s * 0.6 - 6, x + 6, cy + s * 0.6 + 6], fill=WHITE)

def _deg(v):
    return f'{round(v):+d}°'

def weather_card(tm, city, day, nxt):
    """day = dict(code, tmax, tmin, rain, wind, feel); nxt = [(tm, code, tmax, tmin), x3]"""
    W, H = 1080, 1120
    img, d = _canvas(W, H)
    _header(d, W, 'О Б - Ҳ А В О   М А Ъ Л У М О Т И', tm)
    _box(d, [56, 200, W - 56, 620])
    _icon(d, 250, 380, 120, day['code'])
    d.text((250, 560), cond_name(day['code']), font=BOLD(36), fill=WHITE, anchor='mm')
    d.text((480, 240), 'КУНДУЗИ', font=BOLD(26), fill=GOLD)
    _sq(img, (480, 395), _deg(day['tmax']), 230, 'lm', k=0.85)
    d.text((480, 520), 'КЕЧАСИ', font=BOLD(26), fill=GOLD)
    _sq(img, (480, 575), _deg(day['tmin']), 64, 'lm', k=0.85)
    d.text((W - 96, 240), city.upper(), font=BOLD(26), fill=MUTED, anchor='ra')
    for i, (lab, val) in enumerate((('ЁҒИН ЭҲТИМОЛИ', f"{day['rain']}%"), ('ШАМОЛ', f"{round(day['wind'])} м/с"), ('ҲИС ҚИЛИНАДИ', _deg(day['feel'])))):
        x0 = 56 + i * 330
        _box(d, [x0, 640, x0 + 308, 810])
        d.text((x0 + 154, 680), lab, font=BOLD(22), fill=GOLD, anchor='mm')
        _sq(img, (x0 + 154, 755), val, 84, 'mm', k=0.85)
    for i, (t2, code, tmax, tmin) in enumerate(nxt[:3]):
        x0 = 56 + i * 330
        _box(d, [x0, 830, x0 + 308, 1010])
        d.text((x0 + 24, 852), f'{t2.tm_mday}-{SHORT_M[t2.tm_mon - 1]} · {SHORT_D[t2.tm_wday]}', font=BOLD(22), fill=GOLD)
        _icon(d, x0 + 70, 940, 40, code)
        _sq(img, (x0 + 130, 930), _deg(tmax), 70, 'lm', k=0.85)
        d.text((x0 + 132, 985), f'кечаси {_deg(tmin)}', font=REG(20), fill=MUTED, anchor='lm')
    _footer(d, W, 1030, 'Об-ҳаво прогнози')
    return _out(img)

# ---------- NAMOZ ----------
PRAYERS = ['БОМДОД', 'ҚУЁШ', 'ПЕШИН', 'АСР', 'ШОМ', 'ХУФТОН']

def _picon(d, x, y, k):
    if k in (0, 5):
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=GOLD)
        d.ellipse([x - 6, y - 22, x + 22, y + 8], fill=BOX)
    elif k in (1, 4):
        d.pieslice([x - 18, y - 12, x + 18, y + 24], 180, 360, fill=GOLD)
        d.line([(x - 26, y + 7), (x + 26, y + 7)], fill=GOLD, width=3)
        d.line([(x, y - 22), (x, y - 14)], fill=GOLD, width=3)
    else:
        for j in range(8):
            a = math.pi / 4 * j
            d.line([(x + 15 * math.cos(a), y + 15 * math.sin(a)), (x + 22 * math.cos(a), y + 22 * math.sin(a))], fill=GOLD, width=3)
        d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=GOLD)

def prayer_card(tm, city, times):
    W, H = 1080, 1130
    img, d = _canvas(W, H)
    _header(d, W, 'Н А М О З   В А Қ Т Л А Р И', tm)
    for k, (name, t) in enumerate(zip(PRAYERS, times)):
        col, row = k % 2, k // 2
        x0, y0 = 56 + col * 496, 200 + row * 270
        _box(d, [x0, y0, x0 + 472, y0 + 250])
        _picon(d, x0 + 46, y0 + 46, k)
        d.text((x0 + 86, y0 + 46), name, font=BOLD(30), fill=WHITE, anchor='lm')
        _sq(img, (x0 + 236, y0 + 158), t, 170, 'mm')
    d.rounded_rectangle([56, 1012, W - 56, 1090], 20, fill=(22, 32, 80), outline=LINE, width=2)
    d.ellipse([84, 1030, 108, 1054], fill=GOLD)
    d.polygon([(87, 1047), (105, 1047), (96, 1068)], fill=GOLD)
    d.ellipse([92, 1038, 100, 1046], fill=(22, 32, 80))
    d.text((124, 1051), city.upper() + ' ШАҲРИ', font=BOLD(30), fill=GOLD, anchor='lm')
    d.text((W - 90, 1051), '@turon_new', font=BOLD(28), fill=WHITE, anchor='rm')
    return _out(img)

def regions_card(tm, rows):
    W = 1080
    top, hh, rh = 200, 70, 66
    H = top + hh + rh * len(rows) + 110
    img, d = _canvas(W, H)
    _header(d, W, 'В И Л О Я Т Л А Р   Б Ў Й И Ч А', tm)
    xs = [86] + [290 + 118 * i + 59 for i in range(6)]
    d.rounded_rectangle([56, top, W - 56, top + hh - 6], 18, fill=GOLD)
    for i, c in enumerate(['ШАҲАР'] + PRAYERS):
        d.text((xs[i], top + (hh - 6) / 2), c, font=BOLD(22), fill=(20, 28, 60), anchor='lm' if i == 0 else 'mm')
    y = top + hh
    for n, (city, times) in enumerate(rows):
        if n % 2 == 0:
            d.rounded_rectangle([56, y + 3, W - 56, y + rh - 3], 14, fill=BOX)
        d.text((xs[0], y + rh / 2), city, font=BOLD(28), fill=GOLD, anchor='lm')
        for i, t in enumerate(times):
            _sq(img, (xs[i + 1], y + rh / 2), t, 38, 'mm', k=0.82)
        y += rh
    _footer(d, W, H - 88, 'Ҳанафий мазҳаби бўйича ҳисобланган')
    return _out(img)
