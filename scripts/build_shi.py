#!/usr/bin/env python3
"""導入東坡詩：chinese-poetry 全宋詩（底本，繁體）+ Werneror/Poetry（校本，簡體）。

原則同詞：原文只來自數據源；異文只記錄，待主人審定（variants_status: 待主人審閱）。
比對在簡體字形上進行（底本以 OpenCC t2s 轉換），異文以繁體顯示。
"""
import csv
import difflib
import glob
import json
import os
import re
import sys

import opencc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_ci import strip, t, year_from_text  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw')
T2S = opencc.OpenCC('t2s')


def load_base():
    files = sorted(glob.glob(os.path.join(RAW, 'chinese-poetry', '全唐诗', 'poet.song.*.json')),
                   key=lambda p: int(re.search(r'poet\.song\.(\d+)', p).group(1)))
    rows = []
    for f in files:
        for i, d in enumerate(json.load(open(f, encoding='utf8'))):
            if d.get('author') == '蘇軾':
                rows.append((os.path.basename(f), i, d))
    return rows


def load_second(ci_rows):
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, 'Werneror-Poetry', '宋_*.csv'))):
        with open(f, encoding='utf8') as fh:
            for i, r in enumerate(csv.DictReader(fh)):
                if r['作者'] == '苏轼' and (os.path.basename(f), i + 2) not in ci_rows:
                    rows.append((os.path.basename(f), i, r))
    return rows


def main():
    ci = json.load(open(os.path.join(ROOT, 'data', 'ci.json'), encoding='utf8'))
    ci_rows = {(w['source2']['file'], w['source2']['row']) for w in ci if w['source2']}
    base, second = load_base(), load_second(ci_rows)
    sec = [(strip(r['内容']), f, i, r) for f, i, r in second]
    by_prefix = {}
    for item in sec:
        by_prefix.setdefault(item[0][:5], []).append(item)

    works, used, nvar = [], set(), 0
    for n, (fname, idx, d) in enumerate(base, 1):
        wid = f'shi-{n:04d}'
        paras = d['paragraphs']
        key = strip(T2S.convert(''.join(paras)))
        cands = by_prefix.get(key[:5], [])
        best, br = None, 0.0
        for item in cands:
            if item[1:3] in used:
                continue
            r = difflib.SequenceMatcher(None, key, item[0], autojunk=False).ratio()
            if r > br:
                best, br = item, r
        match = best if best and br >= 0.6 else None
        var, src2 = None, None
        if match:
            used.add(match[1:3])
            src2 = {'dataset': 'Werneror/Poetry', 'file': match[1], 'row': match[2] + 2,
                    'title': t(match[3]['题目']), 'similarity': round(br, 3)}
            var = []
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, key, match[0], autojunk=False).get_opcodes():
                if op == 'equal':
                    continue
                v = {'type': op, 'base': t(key[i1:i2]), 'other': t(match[0][j1:j2]),
                     'base_s': key[i1:i2], 'other_s': match[0][j1:j2], 'pos': i1,
                     'context': t(key[max(0, i1 - 4):i1]) + '〔' + t(key[i1:i2]) + '〕' + t(key[i2:i2 + 4])}
                if v['base'] != v['other']:
                    var.append(v)
            nvar += len(var)
        title = d.get('title') or ''
        year, year_note = year_from_text(T2S.convert(title))
        works.append({
            'id': wid, 'title': title, 'text': paras,
            'year': year, 'year_note': year_note, 'year_basis': '題目' if year else None,
            'year_disputed': False, 'year_alt': [], 'place': None, 'place_note': None, 'people': [],
            'source': {'dataset': 'chinese-poetry', 'path': f'全唐诗/{fname}', 'index': idx},
            'source2': src2, 'variants': var,
            'variants_status': '待主人審閱' if var else ('無異文' if match else '第二來源未收'),
            'glyph_note': '底本即為繁體，未經轉換',
            'notes': None, 'notes_status': None,
        })
    json.dump(works, open(os.path.join(ROOT, 'data', 'shi.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(ROOT, 'reports', 'shi_variants.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'title', 'type', 'base', 'other', 'context', 'decision'])
        for wk in works:
            for v in wk['variants'] or []:
                w.writerow([wk['id'], wk['title'], v['type'], v['base'], v['other'], v['context'], ''])
    m = sum(1 for x in works if x['source2'])
    print(f'詩 {len(works)} 首；校本匹配 {m}；異文 {nvar} 條；由題目推定年份 {sum(1 for x in works if x["year"])}')


if __name__ == '__main__':
    main()
