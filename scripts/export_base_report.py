#!/usr/bin/env python3
"""按主人 2026-12-13 所定底本次序（朱本《東坡樂府》→ 四庫本《東坡全集》→《東坡全集》補遺 →《全宋詞》→《全宋詩》）
統計各篇底本，並列出五者皆無的作品。輸出 reports/底本統計.md。"""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ['朱本《東坡樂府》', '四庫本《東坡全集》', '《東坡全集》補遺', '《全宋詞》', '《全宋詩》']


def base_of(kind, w):
    sm = w.get('source_main') or {}
    name = sm.get('name') or sm.get('dataset') or ''
    if kind == 'ci':
        if w.get('buyi') or '補遺' in name: return '《東坡全集》補遺'
        if '東坡樂府' in name: return '朱本《東坡樂府》'
        if '全宋詞' in name: return '《全宋詞》'
    elif kind == 'shi':
        if w.get('siku'): return '四庫本《東坡全集》'
        if w.get('buyi') or w.get('buyi_base'): return '《東坡全集》補遺'
        if (w.get('source') or {}).get('dataset') == 'chinese-poetry': return '《全宋詩》'
    else:
        if w.get('buyi'): return '《東坡全集》補遺'
        if w.get('vol', '').startswith('卷'): return '四庫本《東坡全集》'
    return None


def main(out):
    cnt = {k: collections.Counter() for k in ('ci', 'shi', 'wen')}
    none, cunmu = [], []
    for kind, label in (('ci', '詞'), ('shi', '詩'), ('wen', '文')):
        for w in json.load(open(os.path.join(ROOT, 'data', kind + '.json'), encoding='utf8')):
            b = base_of(kind, w)
            cnt[kind][b or '（五者皆無）'] += 1
            if not b:
                none.append((label, w))
            elif kind == 'shi' and b == '《全宋詩》' and w['title'].startswith('存目'):
                cunmu.append(w)
    L = ['# 各篇底本統計', '', '底本次序（主人 2026-12-13 定）：' + ' → '.join(ORDER) + '。', '',
         '| 體裁 | ' + ' | '.join(ORDER) + ' | 五者皆無 | 合計 |', '|' + '---|' * (len(ORDER) + 3)]
    for kind, label in (('ci', '詞'), ('shi', '詩'), ('wen', '文')):
        c = cnt[kind]
        L.append(f'| {label} | ' + ' | '.join(str(c.get(o, 0) or '') for o in ORDER) + f' | {c.get("（五者皆無）", 0)} | {sum(c.values())} |')
    L += ['', f'## 五者皆無的作品（{len(none)} 篇）', '']
    if none:
        for label, w in none:
            L.append(f'- {label}〈{w["title"]}〉：目前出處 {json.dumps(w.get("source"), ensure_ascii=False)}')
    else:
        L.append('無。本站每一篇都至少見於上述五種之一。')
    L += ['', f'## 附：《全宋詩》中只存題目、首句的「存目」（{len(cunmu)} 條）', '',
          '這些仍以《全宋詩》為底本，但只有篇題與首句、沒有全文；四庫本與補遺都找不到對應全文。', '']
    L += [f'- {w["title"]}：{"".join(w["text"])[:40]}' for w in cunmu]
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print({k: dict(v) for k, v in cnt.items()}, '五者皆無', len(none), '存目', len(cunmu))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'reports', '底本統計.md'))
