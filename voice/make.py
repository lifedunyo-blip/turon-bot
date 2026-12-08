import json, asyncio, os, urllib.request
import edge_tts

j = json.load(open('voice/job.json', encoding='utf-8'))
os.makedirs('out', exist_ok=True)
n = j['name']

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
