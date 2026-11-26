from core import *
import random

SIGNATURE = "👆 @turon_new  Dunyoda va yurtimizda sodir bo‘layotgan eng muhim voqealar — bir manzilda!"
_base_format_post = format_post

def format_post(item):
 text = _base_format_post(item) + "\n\n" + SIGNATURE
 for _ in range(10):
  if len(text) <= CAPTION_LIMIT or not item['summary']:
   break
  item = dict(item)
  item['summary'] = shorten(item['summary'], max(40, len(item['summary']) - (len(text) - CAPTION_LIMIT) - 10))
  text = _base_format_post(item) + "\n\n" + SIGNATURE
 return text

def load_state():
 if STATE_FILE.exists():
  return (json.loads(STATE_FILE.read_text(encoding='utf-8')), False)
 return ([], True)

def save_state(ids):
 STATE_FILE.write_text(json.dumps(ids[-STATE_LIMIT:], ensure_ascii=False, indent=0), encoding='utf-8')

def main():
 token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
 chat = os.environ.get('TELEGRAM_CHANNEL', '')
 if not DRY_RUN and (not token or not chat):
  sys.exit('TELEGRAM_BOT_TOKEN va TELEGRAM_CHANNEL berilmagan.')
 feeds = [f for f in json.loads(FEEDS_FILE.read_text(encoding='utf-8')) if f.get('enabled', True)]
 seen_list, first_run = load_state()
 seen = set(seen_list)
 per_feed = []
 for feed in feeds:
  try:
   items = parse_feed(fetch(feed['url']), feed)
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
 random.shuffle(per_feed)
 queue = []
 while any(per_feed):
  for lst in per_feed:
   if lst:
    queue.append(lst.pop(0))
 to_post = queue[:MAX_POSTS_PER_RUN]
 posted = 0
 for item in to_post:
  text = format_post(localize(item))
  if DRY_RUN:
   log('\n----- POST -----\n[media] ' + str(item.get('video') or item.get('image')) + '\n' + text)
  else:
   try:
    send_post(token, chat, item, text)
    log(f"Joylandi: {item['title']}")
    time.sleep(DELAY_BETWEEN_POSTS)
   except Exception as e:
    log(f'Xato: {e}')
    continue
  seen_list.append(item['id'])
  posted += 1
 if first_run:
  for item in queue[MAX_POSTS_PER_RUN:]:
   seen_list.append(item['id'])
 save_state(seen_list)
 log(f'\nTayyor: {posted} ta post joylandi.')
if __name__ == '__main__':
 main()
