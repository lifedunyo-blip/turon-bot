import json, sys, urllib.request
sys.path.insert(0, '.')
import youtube as YT

j = json.load(open('voice/yt_test.json', encoding='utf-8'))
print('enabled:', YT.enabled())
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read()
if j.get('text'):
    import voice as VO
    img = get(j['img']) if j.get('img') else None
    VO.news_video(j['text'], j['title'], j.get('label', ''), img)
    data = VO.last_video_plain()
else:
    data = get(j['url'])
print('video bytes:', len(data))
print('YouTube video id:', YT.upload(data, j['title'], j['desc']))
