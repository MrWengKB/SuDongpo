#!/usr/bin/env python3
"""列出四庫本《東坡全集》所無、正文不能以四庫本為準的作品，交主人決定底本：
補遺篇目（詞已另定底本，不列）、四庫本卷一至三十二找不到的詩。輸出 reports/non_siku_works.csv。"""
import csv, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    rows = []
    for kind, label in (('ci', '詞'), ('shi', '詩'), ('wen', '文')):
        for w in json.load(open(os.path.join(ROOT, 'data', kind + '.json'), encoding='utf8')):
            if kind == 'wen' and not w.get('buyi'):
                continue
            if kind == 'ci':  # 詞已定：朱本，朱本所無依次補遺、全宋詞（主人 2026-12-13）
                continue
            if kind == 'shi' and w.get('siku'):
                continue
            src = w['source']
            if w.get('buyi'):
                base = '維基文庫《東坡全集》補遺 ' + src['url']
                others, nvar = '（無）', 0
                reason = '補遺，四庫本未收'
            elif kind == 'ci':
                base = 'chinese-poetry 宋詞（《全宋詞》） ' + src['path'] + ' #' + str(src['index'] + 1) + '；正文已按主人決定從校本'
                o = ['Werneror/Poetry ' + w['source2']['file'] + ' 第' + str(w['source2']['row']) + '行'] if w.get('source2') else []
                if w.get('buyi_jiao'):
                    o.append(w['buyi_jiao']['source'])
                if w.get('zhu'):
                    o.append('朱祖謀《東坡樂府》' + w['zhu'].get('vol', ''))
                others = '；'.join(o) or '（無）'
                nvar = len(w.get('variants') or []) + len((w.get('buyi_jiao') or {}).get('items', []))
                reason = '四庫本《東坡全集》不收詞'
            else:
                base = 'chinese-poetry 全宋詩 ' + src['path'] + ' #' + str(src['index'] + 1)
                others = ('Werneror/Poetry ' + w['source2']['file'] + ' 第' + str(w['source2']['row']) + '行') if w.get('source2') else '（無）'
                nvar = len(w.get('variants') or [])
                reason = '存目（只有題目、首句）' if w['title'].startswith('存目') else '四庫本卷一至三十二、卷一百十五未找到'
            rows.append([w['id'], label, w['title'], ''.join(w['text'])[:30], base, others, nvar, reason])
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    with open(os.path.join(ROOT, 'reports', 'non_siku_works.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        cw = csv.writer(f)
        cw.writerow(['id', '體裁', '題目', '正文開頭', '目前底本及出處', '其他可用本子', '異文數', '原因'])
        cw.writerows(rows)
    from collections import Counter
    print(len(rows), Counter((r[1], r[7]) for r in rows))


if __name__ == '__main__':
    main()
