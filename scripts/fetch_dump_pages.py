#!/usr/bin/env python3
"""從維基文庫資料庫轉儲（dumps.wikimedia.org，多流壓縮版）按需取頁：先查索引得各頁所在壓縮流，
再以 HTTP Range 只下載這些流，解出指定標題的 wikitext，存 raw/dpqj_p/。避開 API 限流。
用法：python3 scripts/fetch_dump_pages.py  （標題清單取自 raw/dpqj_p/_index.txt，即維基文庫〈東坡全集〉有標點本目錄）"""
import bz2, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_dpqj_punct import index

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'raw', 'dpqj_p')
DUMP = 'https://dumps.wikimedia.org/zhwikisource/latest/zhwikisource-latest-pages-articles-multistream.xml.bz2'
IDX = os.path.join(ROOT, 'raw', 'dump', 'index.txt.bz2')
UA = 'SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)'


def scan(titles):
    """回傳 {標題: 流起點}，以及所有流起點的有序清單。"""
    found, offs, last = {}, [], None
    with bz2.open(IDX, 'rt', encoding='utf-8') as f:
        for line in f:
            off, _, title = line.rstrip('\n').split(':', 2)
            off = int(off)
            if off != last:
                offs.append(off); last = off
            if title in titles:
                found[title] = off
    return found, offs


def get_stream(start, end):
    req = urllib.request.Request(DUMP, headers={'User-Agent': UA, 'Range': f'bytes={start}-{end - 1}'})
    data = urllib.request.urlopen(req, timeout=300).read()
    return bz2.decompress(data).decode('utf-8')


def pages(xml):
    root = ET.fromstring('<r>' + xml + '</r>')
    for p in root.iter('page'):
        t = p.findtext('title')
        txt = p.find('revision').findtext('text') or ''
        yield t, txt


def main():
    items = index()
    want = {}
    for v, n, t in items:
        want.setdefault(t, []).append((v, n))
    texts = {}
    pending = set(want)
    for round_ in range(3):  # 第二、三輪跟隨重定向
        found, offs = scan(pending)
        nxt = {o: offs[k + 1] for k, o in enumerate(offs[:-1])}
        streams = sorted(set(found.values()))
        print('round', round_, 'titles', len(pending), 'found', len(found), 'streams', len(streams), flush=True)
        redirects = {}
        for k, s in enumerate(streams):
            for t, txt in pages(get_stream(s, nxt.get(s, s + 5_000_000))):
                if t in pending:
                    m = re.match(r'\s*#(?:REDIRECT|重定向)\s*\[\[([^\]|#]+)', txt, re.I)
                    if m:
                        redirects[t] = m.group(1).strip()
                    else:
                        texts[t] = (t, txt)
            if k % 20 == 0:
                print(' stream', k, flush=True)
        # 重定向：原標題 -> 目標
        new_pending = set()
        for src, dst in redirects.items():
            want.setdefault(dst, []).extend(want.get(src, []))
            new_pending.add(dst)
        pending = new_pending - set(texts)
        if not pending:
            break
    n = 0
    for t, locs in want.items():
        if t not in texts:
            continue
        for v, i in locs:
            open(os.path.join(OUT, f'v{v:03d}_{i:04d}.txt'), 'w', encoding='utf8').write('#TITLE ' + t + '\n' + texts[t][1])
            n += 1
    print('written', n, 'of', len(items), flush=True)


if __name__ == '__main__':
    main()
