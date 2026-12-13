#!/usr/bin/env python3
"""校記格式統一（主人 2026-12-13：各篇皆有所本，異文一律作「《某集》又作……」）。
- 以《全宋詩》為底本的詩：Werneror/Poetry 異文改為校記；
- 詞：刪去舊的「繁體選字與補遺本不同」比對（底本已改為朱本，舊比對已不對應）。
執行順序：build_shi_buyi_base.py、build_ci_zhu.py 之後，最後一步。
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WER = 'Werneror/Poetry 本'


def main():
    p = os.path.join(ROOT, 'data', 'shi.json')
    shi = json.load(open(p, encoding='utf8'))
    n = 0
    for w in shi:
        if w.get('siku') or w.get('buyi_base') or w.get('buyi') or not w.get('variants'):
            continue
        w['jiaoji'] = [{'siku': v['base'], 'other': v['other'], 'sources': [WER], 'context': v['context']} for v in w['variants']]
        w['variants_status'] = '以《全宋詩》為底本，他本異文列為校記（主人 2026-12-13 定底本次序）'
        n += len(w['jiaoji'])
    json.dump(shi, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    p = os.path.join(ROOT, 'data', 'ci.json')
    ci = json.load(open(p, encoding='utf8'))
    g = sum(1 for w in ci if w.pop('buyi_glyph', None))
    json.dump(ci, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print('全宋詩底本詩校記', n, '；刪去舊繁體選字比對', g, '首')


if __name__ == '__main__':
    main()
