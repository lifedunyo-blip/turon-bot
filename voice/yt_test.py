import json, sys, urllib.request
sys.path.insert(0, '.')
import youtube as YT

j = json.load(open('voice/yt_test.json', encoding='utf-8'))
print('enabled:', YT.enabled())
data = urllib.request.urlopen(urllib.request.Request(j['url'], headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read()
print('video bytes:', len(data))
print('YouTube video id:', YT.upload(data, j['title'], j['desc']))
