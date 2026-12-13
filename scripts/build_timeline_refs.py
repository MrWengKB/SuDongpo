#!/usr/bin/env python3
"""年表補充：從《宋史》卷三百三十八〈蘇軾傳〉（維基文庫點校本）與維基百科〈蘇軾〉條，
抽出明載年號紀年或公元年份的句子，按年挂到 data/timeline.json 的 refs 欄。

只摘原句，不改寫；每條註明出處與網址。維基百科內容依 CC BY-SA 4.0 授權，摘句附出處。
執行順序：build_timeline.py 之後。
"""
import json
import os
import re
import urllib.parse

import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S2T = opencc.OpenCC('s2tw')
ERAS = [(1034, '景祐'), (1038, '寶元'), (1040, '康定'), (1041, '慶曆'), (1049, '皇祐'),
        (1054, '至和'), (1056, '嘉祐'), (1064, '治平'), (1068, '熙寧'), (1078, '元豐'),
        (1086, '元祐'), (1094, '紹聖'), (1098, '元符'), (1101, '建中靖國')]
NUM = {'元': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
ERA_RE = re.compile('(' + '|'.join(e for _, e in ERAS) + ')([元一二三四五六七八九十]{1,3})年')


def era_year(era, n):
    if n == '元':
        v = 1
    elif '十' in n:
        x, _, y = n.partition('十')
        v = (NUM[x] if x else 1) * 10 + (NUM[y] if y else 0)
    else:
        v = NUM[n]
    return dict((e, s) for s, e in ERAS)[era] + v - 1


def sentences(text):
    return [s for s in re.split(r'(?<=[。！？])', text) if s.strip()]


def strip_wiki(s):
    s = re.sub(r'<ref[^>]*/>', '', s)
    s = re.sub(r'<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    for _ in range(2):
        s = re.sub(r'\{\{(?:YL|a|ruby|專名號|PN|书名号|書名號)\|([^{}|]*)[^{}]*\}\}', r'\1', s)
        s = re.sub(r'\{\{[^{}]*\}\}', '', s)
    s = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r"'{2,}", '', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s


def main():
    tl_path = os.path.join(ROOT, 'data', 'timeline.json')
    tl = json.load(open(tl_path, encoding='utf8'))
    by_year = {e['year']: e for e in tl}
    for e in tl:
        e['refs'] = []

    # 《宋史》本傳：年號紀年；無年號之句沿用上一個年號的年份（傳文按時序敘述），標「承上」
    ss = open(os.path.join(ROOT, 'raw', 'bio', 'songshi338.txt'), encoding='utf8').read()
    a = ss.index('==蘇軾==')
    b = ss.index('==', a + 8) if '==' in ss[a + 8:] else len(ss)
    body = strip_wiki(ss[a:b])
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote('宋史_(維基文庫點校本)/卷338')
    n_ss = 0
    for s in sentences(body):
        s = s.strip().lstrip('」』')
        for m in ERA_RE.finditer(s):
            y = era_year(m.group(1), m.group(2))
            if y in by_year and len(s) <= 160:
                by_year[y]['refs'].append({'source': '《宋史》卷三百三十八〈蘇軾傳〉', 'text': s, 'url': url})
                n_ss += 1
                break

    # 維基百科：公元年份或年號
    wk = open(os.path.join(ROOT, 'raw', 'bio', 'wiki_sushi.txt'), encoding='utf8').read()
    wk = S2T.convert(strip_wiki(wk))
    url = 'https://zh.wikipedia.org/wiki/' + urllib.parse.quote('蘇軾')
    n_wk, seen = 0, set()
    for line in wk.split('\n'):
        if line.startswith(('|', '*', '=', '{', '!')) or 'Category:' in line or '分類:' in line:
            continue
        for s in sentences(line):
            s = s.strip()
            if not s or len(s) > 160 or s in seen:
                continue
            ys = [int(y) for y in re.findall(r'(10[3-9]\d|110[01])年', s)]
            ys += [era_year(m.group(1), m.group(2)) for m in ERA_RE.finditer(s)]
            ys = [y for y in ys if y in by_year]
            if ys:
                seen.add(s)
                by_year[ys[0]]['refs'].append({'source': '維基百科〈蘇軾〉（CC BY-SA 4.0）', 'text': s, 'url': url})
                n_wk += 1
    json.dump(tl, open(tl_path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(f'《宋史》摘句 {n_ss}；維基百科摘句 {n_wk}；有補充的年份 {sum(1 for e in tl if e["refs"])}')


if __name__ == '__main__':
    main()
