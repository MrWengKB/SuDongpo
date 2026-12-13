#!/usr/bin/env python3
"""下載維基文庫上有標點的蘇軾文（東坡志林五卷、作者:蘇軾 頁「賦」「文」兩節所列各篇）原始 wikitext 到 raw/punct/。
只作標點對齊的依據；正文仍以四庫本為準。遇 429 等待重試。"""
import os, re, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'raw', 'punct')
UA = 'SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)'


def raw(title):
    url = 'https://zh.wikisource.org/w/index.php?action=raw&title=' + urllib.parse.quote(title)
    for attempt in range(8):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read().decode('utf8')
            if data.lstrip().startswith('<!DOCTYPE'):
                raise IOError('html error page')
            return data
        except Exception as e:
            print(title, 'retry', e, flush=True); time.sleep(20 * (attempt + 1))
    raise SystemExit('failed ' + title)


def save(name, title):
    p = os.path.join(OUT, name + '.txt')
    if os.path.exists(p) and os.path.getsize(p) > 200:
        return open(p, encoding='utf8').read()
    s = raw(title)
    m = re.match(r'\s*#(?:REDIRECT|重定向)\s*\[\[([^\]|]+)', s, re.I)
    if m:  # 跟隨重定向
        time.sleep(3); title = m.group(1); s = raw(title)
    open(p, 'w', encoding='utf8').write('#TITLE ' + title + '\n' + s)
    print(name, title, len(s), flush=True); time.sleep(3)
    return s


def batch(items):
    """以 API 一次取 50 頁（減少請求數，避開限流）。"""
    import json
    todo = [(n, t) for n, t in items if not os.path.exists(os.path.join(OUT, n + '.txt'))]
    for c in range(0, len(todo), 50):
        part = todo[c:c + 50]
        q = urllib.parse.urlencode({'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'redirects': 1,
                                    'format': 'json', 'formatversion': 2, 'titles': '|'.join(t for _, t in part)})
        for attempt in range(10):
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request('https://zh.wikisource.org/w/api.php?' + q, headers={'User-Agent': UA}), timeout=90))
                break
            except Exception as e:
                print('batch retry', e, flush=True); time.sleep(30 * (attempt + 1))
        else:
            raise SystemExit('batch failed')
        norm = {x['from']: x['to'] for x in d['query'].get('normalized', []) + d['query'].get('redirects', [])}
        pages = {p['title']: p for p in d['query']['pages']}
        for n, t in part:
            tt = t
            while tt in norm:
                tt = norm[tt]
            p = pages.get(tt)
            if p and 'revisions' in p:
                open(os.path.join(OUT, n + '.txt'), 'w', encoding='utf8').write('#TITLE ' + tt + '\n' + p['revisions'][0]['slots']['main']['content'])
            else:
                print('missing', t)
        print('batch', c, len(part), flush=True); time.sleep(10)


def main():
    os.makedirs(OUT, exist_ok=True)
    k, zl = 0, []
    for i, n in enumerate('一二三四五', 1):
        vol = save(f'zhilin{i}', f'東坡志林/卷{n}')
        for t in re.findall(r'\{\{:([^}|]+)\}\}', vol):  # 志林各條為嵌入的獨立頁面
            zl.append((f'zl{k:03d}', t.strip())); k += 1
    batch(zl)
    author = save('author', '作者:蘇軾')
    sec = re.search(r'== ?賦 ?==(.*?)==詩==', author, re.S).group(1)
    titles = [m.split('|')[0] for m in re.findall(r'\*\s*\[\[([^\]]+)\]\]', sec)]
    for k, t in enumerate(titles):
        save(f'piece{k:03d}', t)


if __name__ == '__main__':
    main()
