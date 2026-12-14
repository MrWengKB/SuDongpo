#!/usr/bin/env python3
"""以龍榆生《東坡樂府箋》的編年參證詞的繫年。

資料：scripts/longjian_dating.json（每首詞在龍箋中的卷次、頁碼、所編年份；
由全書重新文字識別、以首句定位、取所在年份標題得出，分歧處逐條核對頁面）。
只錄年份與頁碼，不抄箋注（主人 2026-12-14 定：龍箋只作繫年與存疑處的參考）。

規則：
1. 龍箋所編年份與本站相同：繫年說明後注「龍箋同」及頁碼。
2. 本站年份只是據朱本編次推定，或朱本案語數說並存：改從龍箋（龍箋每年有年份標題，
   編次明確），原說列為另說。
3. 本站年份出自朱本案語單一年份或題序，而龍箋不同：不改，龍箋列為另說，標存疑。
4. 本站未繫年而龍箋編年（或龍氏案語指明年份）：據龍箋繫年。
可重複執行。執行順序：build_dating.py → apply_longjian.py → build_timeline.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = '龍榆生《東坡樂府箋》'
WEAK = {'朱本編次', '朱本案語（數說）', None}


def cite(e):
    return f'{BOOK}{e["vol"]}，頁{e["page"]}'


def main():
    ci_path = os.path.join(ROOT, 'data', 'ci.json')
    ci = json.load(open(ci_path, encoding='utf8'))
    tl = {t['year']: t for t in json.load(open(os.path.join(ROOT, 'data', 'timeline.json'), encoding='utf8'))}
    lj = json.load(open(os.path.join(ROOT, 'scripts', 'longjian_dating.json'), encoding='utf8'))['entries']
    by_id = {w['id']: w for w in ci}
    stats = {'同': 0, '改從龍箋': 0, '另說': 0, '新繫年': 0}
    for e in lj:
        w = by_id[e['id']]
        if w.get('longjian'):           # 已處理過
            continue
        y, old = e['year'], w.get('year')
        reason = f'（{e["note"]}）' if e.get('note') else ''
        w['longjian'] = {'vol': e['vol'], 'page': e['page'], 'year': y}
        alts = w.get('year_alt') or []
        if old == y:
            w['year_note'] = (w.get('year_note') or '') + f'；{cite(e)}同{reason}'
            stats['同'] += 1
        elif old is None:
            w['year'] = y
            w['year_note'] = e.get('note_full') or f'{cite(e)}，編於{y}{reason}'
            w['year_basis'] = '龍箋'
            w['year_disputed'] = bool(e.get('disputed'))
            if e.get('year_alt'):
                alts = [{'year': e['year_alt'], 'note': f'{cite(e)}，龍氏謂丁卯、戊辰間'}]
            stats['新繫年'] += 1
        elif w.get('year_basis') in WEAK:
            alts = [a for a in alts if a['year'] != y]
            alts.insert(0, {'year': old, 'note': w.get('year_note')})
            w['year'] = y
            w['year_note'] = f'{cite(e)}，編於{y}{reason}'
            w['year_basis'] = '龍箋編次'
            w['year_disputed'] = False
            stats['改從龍箋'] += 1
        else:
            alts = alts + [{'year': y, 'note': f'{cite(e)}，編於{y}{reason}'}]
            w['year_disputed'] = True
            stats['另說'] += 1
        w['year_alt'] = alts
        if w['year'] != old:            # 詞作掛地點：僅當該年只在一地時推定（同 build_timeline.py）
            pl = tl[w['year']]['place']
            w['place'], w['place_note'] = (pl[0], '據年表推定') if len(pl) == 1 else (None, None)
    json.dump(ci, open(ci_path, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(stats, f'；已繫年 {sum(1 for w in ci if w["year"])} / {len(ci)}')


if __name__ == '__main__':
    main()
