#!/usr/bin/env python3
"""按同詞牌、同字數（同體）的詞補標點，並做一致性檢查（主人 2026-12-13 指示）。
- 每首詞的「斷句式」＝每個標點落在第幾字之後（不計標點）。同詞牌、同總字數者視為同一體。
- 標點待補（punct_note）的詞：若同體其他詞（至少兩首）的斷句式完全一致，按該式重新斷句（標點種類取各例最多者），並注明；不一致則不動。
- 一致性檢查：同體三首以上時，與多數斷句式不同者列入 reports/ci_punct_consistency.csv，不改，待主人審。
執行順序：build_ci_zhu.py 之後。
"""
import csv, json, os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUN = set('，。、；：？！')


def pattern(lines):
    t = ''.join(lines)
    pos, n = {}, 0
    for c in t:
        if c in PUN:
            if n:
                pos[n] = c
        elif c not in '「」『』《》〈〉（）… 　':
            n += 1
    return n, pos


def main():
    p = os.path.join(ROOT, 'data', 'ci.json')
    ci = json.load(open(p, encoding='utf8'))
    groups = defaultdict(list)
    for w in ci:
        n, pos = pattern(w['text'])
        w['_n'], w['_pos'] = n, pos
        groups[(w['cipai'], n)].append(w)
    fixed, rows = [], []
    for (cp, n), ws in groups.items():
        ok = [w for w in ws if not w.get('punct_note')]
        keys = Counter(tuple(sorted(w['_pos'])) for w in ok)
        for w in ws:
            if w.get('punct_note') and len(keys) == 1 and len(ok) >= 2:
                (k,) = keys
                marks = {i: Counter(x['_pos'][i] for x in ok).most_common(1)[0][0] for i in k}
                plain = [c for c in ''.join(w['text']) if c not in PUN]
                out, m = [], 0
                for c in plain:
                    out.append(c)
                    if c not in '「」『』《》〈〉（）… 　':
                        m += 1
                        if m in marks:
                            out.append(marks[m])
                txt = ''.join(out)
                lines, cur = [], ''
                for c in txt:
                    cur += c
                    if c in '。？！':
                        lines.append(cur); cur = ''
                if cur:
                    lines.append(cur)
                w['text'] = lines
                w['punct_note'] = None
                w['punct_by_cipai'] = f'標點按本站同詞牌、同字數（{n} 字）的 {len(ok)} 首〈{cp}〉斷句補定'
                fixed.append(w['id'])
        if len(ok) >= 3 and len(keys) > 1:
            major, cnt = keys.most_common(1)[0]
            if cnt / len(ok) >= 0.5:
                for w in ok:
                    k = tuple(sorted(w['_pos']))
                    if k != major:
                        extra = sorted(set(k) - set(major)); miss = sorted(set(major) - set(k))
                        rows.append([w['id'], cp, n, w['title'], ''.join(w['text']), f'{cnt}/{len(ok)}',
                                     ' '.join(map(str, extra)), ' '.join(map(str, miss))])
    for w in ci:
        w.pop('_n'); w.pop('_pos')
    json.dump(ci, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(ROOT, 'reports', 'ci_punct_consistency.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        cw = csv.writer(f)
        cw.writerow(['id', '詞牌', '字數', '題', '正文', '多數式佔同體', '多斷處（第幾字後）', '少斷處（第幾字後）'])
        cw.writerows(rows)
    print('按詞牌補標點', fixed, '；與同體多數斷句不同', len(rows), '首；同體組（三首以上）',
          sum(1 for k, ws in groups.items() if len(ws) >= 3))


if __name__ == '__main__':
    main()
