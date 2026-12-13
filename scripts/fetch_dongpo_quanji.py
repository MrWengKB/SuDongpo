#!/usr/bin/env python3
"""下載維基文庫《東坡全集 (四庫全書本)》卷首（含王宗稷《東坡先生年譜》，存為 000.txt）及卷001–卷115 原始 wikitext 到 raw/dpqj/。遇 429 等待重試。"""
import os, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'raw', 'dpqj')
os.makedirs(OUT, exist_ok=True)
UA = 'SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)'
for n in range(0, 116):
    path = os.path.join(OUT, f'{n:03d}.txt')
    if os.path.exists(path) and os.path.getsize(path) > 500:
        continue
    title = f'東坡全集_(四庫全書本)/卷{n:03d}' if n else '東坡全集_(四庫全書本)'
    url = 'https://zh.wikisource.org/w/index.php?action=raw&title=' + urllib.parse.quote(title)
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            data = urllib.request.urlopen(req, timeout=60).read()
            open(path, 'wb').write(data)
            print(n, len(data), flush=True)
            break
        except Exception as e:
            wait = 15 * (attempt + 1)
            print(n, 'retry', e, wait, flush=True)
            time.sleep(wait)
    time.sleep(2)
