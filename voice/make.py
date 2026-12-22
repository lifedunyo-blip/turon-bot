import json, asyncio, os, urllib.request
import sys

j = json.load(open('voice/job.json', encoding='utf-8'))
os.makedirs('out', exist_ok=True)
n = j['name']

if j.get('engine') == 'ytlong':
    sys.path.insert(0, os.getcwd())
    import ytlong as YL
    print('AISHA key bor:', bool(os.environ.get('AISHA_API_KEY')))
    mp4, head = YL.build({'text': j['text'], 'img': (j.get('images') or [None])[0]}, print)
    open(f'out/{n}.mp4', 'wb').write(mp4)
    print(os.listdir('out'))
    sys.exit(0)

if j.get('engine') == 'aisha':
    sys.path.insert(0, os.getcwd())
    import voice as VO
    key = os.environ.get('AISHA_API_KEY', '').strip()
    print('AISHA key bor:', bool(key))
    img = None
    if j.get('images'):
        r = urllib.request.Request(j['images'][0], headers={'User-Agent': 'Mozilla/5.0'})
        img = urllib.request.urlopen(r, timeout=30).read()
    vdata = None
    if j.get('video'):  # 22.12: asl video (Telegram postidagi)
        r = urllib.request.Request(j['video'], headers={'User-Agent': 'Mozilla/5.0'})
        vdata = urllib.request.urlopen(r, timeout=60).read()
        print('Video yuklandi:', len(vdata), 'bayt', flush=True)
    for v in j.get('variants') or [{'suffix': '', 'opt': {}}]:
        VO.AISHA_OPT.update(v.get('opt', {}))
        if v.get('voice'):
            VO.AISHA_VOICE = v['voice']
        audio, words = VO.tts_aisha(j['text'], key)
        m = n + ('_' + v['suffix'] if v.get('suffix') else '')
        mp4 = VO.render(audio, words, j.get('head', ''), j.get('label', ''), img_data=img, brand=j.get('brand', True),
                        flags=VO._flag_codes(j.get('ig_text', '')), latin=j.get('latin', False), video_data=vdata)
        open(f'out/{m}.mp4', 'wb').write(mp4)
        if j.get('ig_text'):  # 22.12: qo'lda tanlangan yangilikni Instagram Reels'ga joylash
            import instagram as IG
            print('Instagram Reels:', IG.post_reel_mp4(mp4, j['ig_text'], question=j.get('question')), flush=True)
    print(os.listdir('out'))
    sys.exit(0)

import edge_tts

async def go():
    kw = dict(rate=j.get('rate', '+0%'))
    try:
        c = edge_tts.Communicate(j['text'], j.get('voice', 'uz-UZ-SardorNeural'), boundary='WordBoundary', **kw)
    except TypeError:
        c = edge_tts.Communicate(j['text'], j.get('voice', 'uz-UZ-SardorNeural'), **kw)
    subs = []
    with open(f'out/{n}.mp3', 'wb') as f:
        async for ch in c.stream():
            if ch['type'] == 'audio':
                f.write(ch['data'])
            elif 'Boundary' in ch['type']:
                subs.append({k: ch.get(k) for k in ('type', 'offset', 'duration', 'text')})
    json.dump(subs, open(f'out/{n}.json', 'w', encoding='utf-8'), ensure_ascii=False)

asyncio.run(go())
for i, u in enumerate(j.get('images', [])):
    try:
        r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        open(f'out/{n}_img{i}.jpg', 'wb').write(urllib.request.urlopen(r, timeout=30).read())
    except Exception as e:
        print('img', i, e)
print(os.listdir('out'))
