#!/usr/bin/env python3
"""以維基文庫《東坡全集》補遺的繁體詞文比對本站詞（本站詞底本為簡體，經 OpenCC 轉繁）。
逐字對齊（去標點；先轉簡對齊，再比原字）後，每處不同分三類：
  轉換選字：兩字簡化後相同，而在 MEANING 所列意義不同的字組內（如 雲/云、後/后、髮/發、餘/余）——程式選字可能有誤，列出待審；
  異寫：兩字簡化後相同，只是寫法習慣不同（如 裏/裡、閒/閑、捲/卷）——不算錯，只列出；
  異文：兩字簡化後也不同——真正的文字出入，作為校記寫入詞頁（「《東坡全集》補遺作某」），正文不改。
輸出 reports/ci_buyi_compare.csv；data/ci.json 每首加 buyi_jiao（異文校記）與 buyi_glyph（轉換選字待審）。
執行順序：build_buyi.py 之後。
"""
import csv, difflib, json, os, re, sys
import opencc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_buyi import clean_body

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T2S, TW2T = opencc.OpenCC('t2s'), opencc.OpenCC('tw2t')
# 簡體一字對應意義不同的繁體字（選錯即錯字）；其餘一對多（閒/閑、捲/卷、迴/回之類）只是寫法習慣，歸「異寫」
MEANING = ['余餘', '發髮', '云雲', '干乾幹', '系係繫', '須鬚', '只隻', '里裡裏', '征徵', '鍾鐘', '後后', '台臺颱', '松鬆', '面麵',
           '斗鬥', '谷穀', '獲穫', '歷曆', '沖衝', '范範', '制製', '准準', '復複', '匯彙', '盡儘', '丑醜', '朴樸', '卜蔔', '致緻',
           '舍捨', '蒙濛矇懞', '咸鹹', '才纔', '借藉', '吊弔', '凶兇', '布佈', '表錶', '別彆', '党黨', '淀澱', '冬鼕', '向嚮']


def meaning_pair(x, y):
    return any(x in g and y in g for g in MEANING)


PUN = set('，。、；：？！「」『』（）《》〈〉…—·.,;:?! \n　')


def chars(s):
    return [(i, c) for i, c in enumerate(s) if c not in PUN]


def main():
    rep = json.load(open(os.path.join(ROOT, 'reports', 'buyi.json'), encoding='utf8'))
    p = os.path.join(ROOT, 'data', 'ci.json')
    ci = json.load(open(p, encoding='utf8'))
    by = {w['id']: w for w in ci}
    rows = []
    for w in ci:
        w.pop('buyi_jiao', None); w.pop('buyi_glyph', None)
    seen = set()
    for r in rep:
        if r['status'] != '重出' or not (r.get('match') or '').startswith('ci-') or r['match'] in seen:
            continue
        seen.add(r['match'])
        w = by[r['match']]
        f = os.path.join(ROOT, 'raw', 'dpqj_p', f'v115_{r["n"]:04d}.txt')
        raw = open(f, encoding='utf8').read()
        page = raw.split('\n', 1)[0].replace('#TITLE ', '')
        wiki, _ = clean_body(raw.split('\n', 1)[1])
        ours = ''.join(w['text'])
        simp = ''.join(w.get('text_adopted_s') or [])
        oc, wc = chars(ours), chars(wiki)
        sc = chars(simp) if len(chars(simp)) == len(oc) else None
        a = [T2S.convert(c) for _, c in oc]
        b = [T2S.convert(c) for _, c in wc]
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        jiao, glyph = [], []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == 'equal':
                for d in range(i2 - i1):
                    x, y = oc[i1 + d][1], wc[j1 + d][1]
                    if x == y:
                        continue
                    kind = '轉換選字' if meaning_pair(x, y) else '異寫'
                    pos = oc[i1 + d][0]
                    ctx = ours[max(0, pos - 5):pos + 6]
                    s = sc[i1 + d][1] if sc else ''
                    rows.append([w['id'], w['title'], kind, s, x, y, ctx, page])
                    if kind == '轉換選字':
                        glyph.append({'simplified': s, 'ours': x, 'buyi': y, 'context': ctx})
            else:
                x = ''.join(c for _, c in oc[i1:i2]); y = ''.join(c for _, c in wc[j1:j2])
                if tag == 'insert' and (j1 == 0 or i1 == len(oc)):
                    continue  # 補遺頁多出的小序、題記，不算異文
                pos = oc[i1][0] if i1 < len(oc) else len(ours)
                ctx = ours[max(0, pos - 5):pos + max(1, len(x)) + 5]
                rows.append([w['id'], w['title'], '異文', '', x, y, ctx, page])
                jiao.append({'ours': x, 'buyi': y, 'context': ctx})
        if jiao:
            w['buyi_jiao'] = {'source': '維基文庫《東坡全集》補遺〈' + page + '〉', 'url': 'https://zh.wikisource.org/wiki/' + page, 'items': jiao}
        if glyph:
            w['buyi_glyph'] = glyph
    json.dump(ci, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(ROOT, 'reports', 'ci_buyi_compare.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        cw = csv.writer(f)
        cw.writerow(['id', 'title', 'type', 'simplified_source', 'ours', 'buyi', 'context_ours', 'buyi_page'])
        cw.writerows(rows)
    from collections import Counter
    print('比對詞', len(seen), Counter(r[2] for r in rows), '涉及', len({r[0] for r in rows if r[2] == '異文'}), '首有異文')


if __name__ == '__main__':
    main()
