#!/usr/bin/env python3
"""下載維基文庫〈東坡全集〉有標點本（按四庫本卷次編排的單篇頁面）。只取文的卷033–卷115。
索引存 raw/dpqj_p/_index.txt；各篇以 API 每次 50 頁批量取得，存 raw/dpqj_p/v<卷>_<序>.txt。可斷點續傳。"""
import json, os, re, sys, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'raw', 'dpqj_p')
UA = 'SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)'
VOL_MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 33


def index():
    s = open(os.path.join(OUT, '_index.txt'), encoding='utf8').read()
    parts = re.split(r'\*\[\[/卷(\d+)\|[^\]]*\]\]', s)
    items = []
    for k in range(1, len(parts), 2):
        v = int(parts[k])
        for n, t in enumerate(re.findall(r'#\s*\[\[([^\]|]+)', parts[k + 1])):
            items.append((v, n, t.strip()))
    return items


def main():
    items = [x for x in index() if x[0] >= VOL_MIN]
    todo = [x for x in items if not os.path.exists(os.path.join(OUT, f'v{x[0]:03d}_{x[1]:04d}.txt'))
            and not os.path.exists(os.path.join(OUT, f'v{x[0]:03d}_{x[1]:04d}.missing'))]
    print('total', len(items), 'todo', len(todo), flush=True)
    for c in range(0, len(todo), 50):
        part = todo[c:c + 50]
        q = urllib.parse.urlencode({'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'redirects': 1,
                                    'format': 'json', 'formatversion': 2, 'titles': '|'.join(t for _, _, t in part)})
        for attempt in range(12):
            try:
                req = urllib.request.Request('https://zh.wikisource.org/w/api.php', data=q.encode(), headers={'User-Agent': UA})
                d = json.load(urllib.request.urlopen(req, timeout=120))
                break
            except Exception as e:
                print('retry', c, e, flush=True); time.sleep(30 * (attempt + 1))
        else:
            raise SystemExit('failed')
        norm = {x['from']: x['to'] for x in d['query'].get('normalized', []) + d['query'].get('redirects', [])}
        pages = {p['title']: p for p in d['query']['pages']}
        for v, n, t in part:
            tt = t
            seen = 0
            while tt in norm and seen < 5:
                tt = norm[tt]; seen += 1
            p = pages.get(tt)
            base = os.path.join(OUT, f'v{v:03d}_{n:04d}')
            if p and 'revisions' in p:
                open(base + '.txt', 'w', encoding='utf8').write('#TITLE ' + tt + '\n' + p['revisions'][0]['slots']['main']['content'])
            else:
                open(base + '.missing', 'w').write(t)
        print('batch', c, flush=True)
        time.sleep(6)


if __name__ == '__main__':
    main()
