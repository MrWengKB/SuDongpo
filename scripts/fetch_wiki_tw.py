#!/usr/bin/env python3
"""取維基百科繁體版（臺灣正體，variant=zh-tw）的條目全文（維基百科自身的繁簡轉換系統輸出），存 raw/wiki_tw/。
用於年表摘句、人物簡介，取代此前本站以 OpenCC 自行轉換的文字。"""
import html, json, os, re, sys, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'raw', 'wiki_tw')
UA = 'SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)'
TITLES = ['蘇軾', '蘇洵', '蘇轍', '王弗', '王閏之', '王朝雲', '歐陽修', '王安石', '黃庭堅', '秦觀', '佛印 (宋朝)', '陳慥']


def text_of(title):
    q = urllib.parse.urlencode({'action': 'parse', 'page': title, 'prop': 'text', 'variant': 'zh-tw', 'redirects': 1,
                                'format': 'json', 'formatversion': 2, 'disablelimitreport': 1, 'disableeditsection': 1})
    for a in range(8):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request('https://zh.wikipedia.org/w/api.php?' + q, headers={'User-Agent': UA}), timeout=60))
            h = d['parse']['text']
            h = re.sub(r'<(style|script|table|sup)[^>]*>.*?</\1>', '', h, flags=re.S)
            h = re.sub(r'</p>|<br\s*/?>|</li>|</h\d>', '\n', h)
            t = html.unescape(re.sub(r'<[^>]+>', '', h))
            return re.sub(r'\n{2,}', '\n', t)
        except Exception as e:
            print(' retry', title, e, flush=True); time.sleep(30 * (a + 1))
    raise SystemExit('failed ' + title)


for t in TITLES:
    f = os.path.join(OUT, t.replace(' ', '_') + '.txt')
    if os.path.exists(f):
        continue
    open(f, 'w', encoding='utf8').write(text_of(t))
    print('ok', t, flush=True)
    time.sleep(20)
