#!/usr/bin/env python3
"""把年表的維基百科摘句、人物簡介換成維基百科繁體版（zh-tw，raw/wiki_tw/）的對應文字。
做法：本站原句（OpenCC 轉換）與繁體版全文去標點、轉簡後逐字定位，取繁體版同一段原文替換；找不到的保留原句並計數。
執行順序：build_timeline_refs.py、build_map_people.py 之後。"""
import difflib, json, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_punct_wen import nchar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = set('，。、；：？！「」『』（）()《》〈〉…—·,.;:?! \n　')


def load(title):
    f = os.path.join(ROOT, 'raw', 'wiki_tw', title.replace(' ', '_') + '.txt')
    return open(f, encoding='utf8').read() if os.path.exists(f) else None


def find(quote, full):
    """回傳 full 中對應 quote 的子串（含原標點），找不到回 None。"""
    qn = ''.join(nchar(c) for c in quote if c not in SKIP)
    idx = [i for i, c in enumerate(full) if c not in SKIP]
    fn = ''.join(nchar(full[i]) for i in idx)
    k = -1
    for j in range(0, max(1, len(qn) - 12), 4):  # 原句可能刪了括注（如生卒年），用後面的字定位
        kk = fn.find(qn[j:j + 12])
        if kk >= 0:
            k = max(0, kk - j - 40); break
    if k < 0:
        return None
    sm = difflib.SequenceMatcher(None, qn, fn[k:k + len(qn) + 80], autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    if sum(b.size for b in blocks) < 0.9 * len(qn):
        return None
    k += blocks[0].b
    blocks = [type(b)(b.a, b.b - blocks[0].b, b.size) for b in blocks]
    end = k + blocks[-1].b + blocks[-1].size - 1
    s, e = idx[k], idx[end] + 1
    while e < len(full) and full[e] in '。，；：？！」）〉》':
        e += 1
    out = full[s:e].strip()
    # 原句沒有的括注（多為生卒年、讀音），照原句的處理刪去
    import re
    for m in re.findall(r'（[^（）]*）|\([^()]*\)', out):
        if m not in quote and m.strip('（）()') not in quote:
            out = out.replace(m, '', 1)
    return out


def diffcount(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(max(i2 - i1, j2 - j1) for t, i1, i2, j1, j2 in sm.get_opcodes() if t != 'equal')


def main():
    stats = {'摘句換用': 0, '摘句未找到': 0, '簡介換用': 0, '簡介未找到': 0, '改動字數': 0, '有改動的段': 0}
    tp = os.path.join(ROOT, 'data', 'timeline.json')
    tl = json.load(open(tp, encoding='utf8'))
    full = load('蘇軾')
    for y in tl:
        for r in y.get('refs') or []:
            if '維基' not in r['source'] or not full:
                continue
            old = r.get('text_opencc') or r['text']
            new = find(old, full)
            if new:
                r['text_opencc'] = old
                r['text'] = new
                r['source'] = '維基百科（繁體版）〈蘇軾〉（CC BY-SA 4.0）'
                r['url'] = 'https://zh.wikipedia.org/zh-tw/' + urllib.parse.quote('蘇軾')
                d = diffcount(old, new)
                stats['摘句換用'] += 1; stats['改動字數'] += d; stats['有改動的段'] += d > 0
            else:
                stats['摘句未找到'] += 1
    json.dump(tl, open(tp, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    pp = os.path.join(ROOT, 'data', 'people.json')
    ps = json.load(open(pp, encoding='utf8'))
    for p in ps:
        b = p.get('bio')
        if not b:
            continue
        title = urllib.parse.unquote(b['url'].rsplit('/', 1)[-1])
        f = load(title)
        old = b.get('text_opencc') or b['text']
        new = find(old, f) if f else None
        if new:
            b['text_opencc'] = old
            b['text'] = new
            b['source'] = '維基百科（繁體版）〈' + title + '〉'
            b['url'] = 'https://zh.wikipedia.org/zh-tw/' + urllib.parse.quote(title)
            d = diffcount(old, new)
            stats['簡介換用'] += 1; stats['改動字數'] += d; stats['有改動的段'] += d > 0
        else:
            stats['簡介未找到'] += 1
            print('  未找到', title)
    json.dump(ps, open(pp, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(stats)


if __name__ == '__main__':
    main()
