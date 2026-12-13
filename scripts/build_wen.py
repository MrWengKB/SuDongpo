#!/usr/bin/env python3
"""導入蘇軾文、奏章、書信、題跋等：維基文庫《東坡全集》四庫全書本 卷033–卷115。

原文照錄四庫本（無標點），僅把維基模板還原為文字：
- {{SK anchor|題}} → 篇題；{{SK notes|注}} → 原注，以（）標示；{{YL|元祐六年}} → 元祐六年
- {{SKchar|n}} → □（四庫本中無法編碼的字，記入 missing_chars）
未有 {{SK anchor}} 的篇題按行長與文體字推斷，標 title_inferred，待審。
目前為單源，待以第二來源（如 ctext、中華書局本）校對。
"""
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_ci import year_from_text  # noqa: E402
import opencc  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'dpqj')
T2S = opencc.OpenCC('t2s')

CATEGORY = [  # (卷起, 卷止, 類別)
    (33, 33, '賦'), (34, 34, '序'), (35, 38, '記'), (39, 39, '傳'), (40, 44, '論'),
    (45, 50, '策'), (51, 66, '奏議'), (67, 69, '表狀'), (70, 71, '啓'), (72, 76, '書'),
    (77, 85, '尺牘'), (86, 88, '碑'), (89, 90, '墓誌行狀'), (91, 91, '祭文'), (92, 92, '雜著'),
    (93, 93, '題跋'), (94, 98, '贊銘頌'), (99, 99, '祝文'), (100, 100, '雜文'), (101, 105, '志林'),
    (106, 114, '制誥'), (115, 115, '樂語'),
]
TITLE_END = '論賦記序敘傳狀表啓啟書銘贊讚頌文跋說説解疏子帖詞詔制勅敕語首篇疏議策問辭銘'
TITLE_START = ('與', '答', '上', '謝', '賀', '代', '書', '跋', '題', '記', '乞', '論', '辭', '再', '又')


def category(vol):
    return next(c for a, b, c in CATEGORY if a <= vol <= b)


_SK = None


def skchars():
    """維基文庫 Module:SKchar 的字表（raw/skchar/，取自維基文庫資料庫轉儲）：四庫本罕用字形編號 → 本字（字庫有此字時）。"""
    global _SK
    if _SK is None:
        _SK = {}
        f = os.path.join(os.path.dirname(RAW), 'skchar', 'Module_SKchar.txt')
        if os.path.exists(f):
            for k, v in re.findall(r"\['(\d+)'\]=\{([^}]*)\}", open(f, encoding='utf8').read()):
                m = re.match(r'\s*"([^"]+)"', v)
                if m:
                    _SK[k] = m.group(1)
    return _SK


def clean(line, notes_paren=True):
    # SKchar：字表有本字的換成本字；沒有的（字庫無此字形）仍以□標示，計為缺字
    line = re.sub(r'\{\{SKchar\|(\d+)\}\}', lambda m: skchars().get(m.group(1), m.group(0)), line)
    missing = len(re.findall(r'\{\{SKchar\|[^}]*\}\}', line))
    line = re.sub(r'\{\{SKchar\|[^}]*\}\}', '□', line)
    line = re.sub(r'\{\{YL\|([^}|]*)\}\}', r'\1', line)
    # SK notes 可能嵌套 YL，已先處理 YL
    line = re.sub(r'\{\{SK notes\|([^{}]*)\}\}', (lambda m: '（' + m.group(1) + '）') if notes_paren else '', line)
    line = re.sub(r'\{\{[^{}]*\}\}', '', line)
    line = re.sub(r'<[^>]+>', '', line)
    return line.replace('　', '').replace('﻿', '').strip(), missing


def parse_vol(vol):
    s = open(os.path.join(RAW, f'{vol:03d}.txt'), encoding='utf8').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    lines = [l for l in s.split('\n') if l.strip()]
    works, cur = [], None
    started = False
    for idx, raw in enumerate(lines):
        if 'SKQS header' in raw or '欽定四庫全書' in raw and len(raw) < 30:
            continue
        if re.search(r'東坡全集[巻卷]', raw):
            started = True
            continue
        if not started:
            continue
        m = re.match(r'\s*\{\{SK anchor\|([^}]*)\}\}(.*)$', raw)
        if m:
            title = re.sub(r'cq=\d+', '', m.group(1)).strip()
            note, _ = clean(m.group(2))
            if title == '又' and cur:
                title = cur['base_title'] + '（又）'
                base = cur['base_title']
            else:
                base = title
            cur = {'title': title, 'base_title': base, 'subtitle': note or None, 'paras': [],
                   'title_inferred': False, 'missing': 0}
            works.append(cur)
            continue
        text, miss = clean(raw)
        if not text:
            continue
        nxt = clean(lines[idx + 1])[0] if idx + 1 < len(lines) else ''
        plain = re.sub(r'（[^）]*）', '', text)
        looks_title = (len(plain) <= 26 and nxt and len(nxt) > len(plain)
                       and (plain[-1] in TITLE_END or plain.startswith(TITLE_START))
                       and not (cur and not cur['paras']))
        if looks_title or cur is None:
            cur = {'title': plain, 'base_title': plain, 'subtitle': None, 'paras': [],
                   'title_inferred': True, 'missing': 0}
            works.append(cur)
            continue
        cur['paras'].append(text)
        cur['missing'] += miss
    return [w for w in works if w['paras']]


def main():
    out, n = [], 0
    for vol in range(33, 116):
        for w in parse_vol(vol):
            cat = category(vol)
            if vol == 115 and re.search(r'[閤閣][一二三四五六七八九]首$', w['title']):
                cat = '帖子詞'  # 卷一百十五卷首的春帖子詞、端午帖子詞：五言、七言絕句，貼於宮中門帳；其後賀詞語、教坊詞為樂語
            n += 1
            head = w['title'] + ''.join(w['paras'])[:80]
            # 四庫本年號用字的異體（熈寧、熙寜、元豊、慶厯、嘉佑）先統一再推年
            for a, b in (('熈', '熙'), ('寜', '寧'), ('豊', '豐'), ('厯', '曆'), ('嘉佑', '嘉祐'), ('元佑', '元祐')):
                head = head.replace(a, b)
            year, note = year_from_text(T2S.convert(head))
            page = f'東坡全集_(四庫全書本)/卷{vol:03d}'
            out.append({
                'id': f'wen-{n:04d}', 'title': w['title'], 'subtitle': w['subtitle'],
                'category': cat, 'vol': f'卷{vol}', 'text': w['paras'],
                'title_inferred': w['title_inferred'], 'missing_chars': w['missing'],
                'year': year, 'year_note': (note.replace('題序', '題目或篇首') if note else None),
                'year_basis': '篇首紀年' if year else None, 'year_disputed': False, 'year_alt': [],
                'place': None, 'place_note': None, 'people': [],
                'source': {'dataset': '維基文庫《東坡全集》四庫全書本', 'vol': f'卷{vol}',
                           'url': 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(page)},
                'source2': None, 'variants': None, 'variants_status': '單源，待以第二來源校對',
                'glyph_note': '照錄四庫本字形，無標點', 'notes': None, 'notes_status': None,
            })
    json.dump(out, open(os.path.join(ROOT, 'data', 'wen.json'), 'w', encoding='utf8'),
              ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    c = Counter(w['category'] for w in out)
    print(f'文 {len(out)} 篇；推斷篇題 {sum(w["title_inferred"] for w in out)}；含缺字 {sum(1 for w in out if w["missing_chars"])}；'
          f'篇首紀年推定 {sum(1 for w in out if w["year"])}')
    print(dict(c))


if __name__ == '__main__':
    main()
