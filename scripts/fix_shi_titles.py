#!/usr/bin/env python3
"""修正 data/shi.json 中篇題誤連小序、他人原唱或他篇正文者（主人 2026-12-14 反映〈中秋見月和子由〉篇題過長）。

四庫本導入時，篇題抽取把篇題前後的小序、附錄的他人原唱、甚至相鄰作品的題目和正文都連進了篇題。
本腳本按下表逐條拆開：篇題取四庫本篇題本身；蘇軾自己的小序移入 subtitle（頁面以小序樣式顯示）；
他人文字或他篇文字移入 title_attached（頁面註明），不刪除任何文字。原篇題保存在 title_raw。
篇題取不到四庫本原字者用《全宋詩》題，並於 title_note 注明。可重複執行（以 title_raw 為準）。

用法：python3 scripts/fix_shi_titles.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'shi.json')

# (id, 篇題頭, 篇題尾, 移出部分的性質, 新篇題, 附註)
# 原篇題 = 頭 + 中間 + 尾；新篇題缺省為「頭 尾」；中間移出。
FIXES = [
    ('shi-0082', '鳳翔八觀', '石鼓', 'preface', None, None),
    ('shi-0463', '孤山二詠', '柏堂', 'preface', '孤山二詠 柏堂', '「柏堂」為小序末句，亦為本首篇題（《全宋詩》題「孤山二詠 柏堂」），小序仍保留此二字。'),
    ('shi-1041', '五禽言', ' 其一', 'preface', None, None),
    ('shi-1042', '五禽言', ' 其二', 'preface', None, None),
    ('shi-1043', '五禽言', ' 其三', 'preface', None, None),
    ('shi-1044', '五禽言', ' 其四', 'preface', None, None),
    ('shi-1045', '五禽言', ' 其五', 'preface', None, None),
    ('shi-1208', '廬山二勝', '開先漱玉亭', 'preface', None, None),
    ('shi-2121', '兩橋詩', '東新橋', 'preface', '兩橋詩 東新橋', '「東新橋」為小序末句，亦為本首篇題（《全宋詩》題「兩橋詩 東新橋」），小序仍保留此三字。'),
    ('shi-2145', '', '和時運四首 其一', 'attached', None, '四庫本此首前有蘇轍〈追和陶淵明詩引〉，為和陶詩卷首之文。'),
    ('shi-2146', '', '和時運四首 其二', 'attached', None, '同上。'),
    ('shi-2147', '', '和時運四首 其三', 'attached', None, '同上。'),
    ('shi-2148', '', '和時運四首 其四', 'attached', None, '同上。'),
    ('shi-2213', '和癸卯歳始春懐古田舍', ' 其一', 'preface', None, None),
    ('shi-2214', '和癸卯歳始春懐古田舍', ' 其二', 'preface', None, None),
    ('shi-2442', '坤成節集英殿宴教坊詞', '', 'preface', None, '小序為教坊致語，正文為口號。'),
    ('shi-2443', '集英殿秋宴教坊詞', '', 'preface', None, '小序為教坊致語，正文為口號。'),
    ('shi-2444', '興龍節集英殿宴教坊詞', '', 'preface', None, '小序為教坊致語，正文為口號。'),
    ('shi-2445', '興龍節集英殿宴教坊詞', '', 'preface', None, '小序為教坊致語，正文為口號。'),
    ('shi-2446', '紫宸殿正旦教坊詞', '', 'preface', None, '小序為教坊致語，正文為口號。'),
    ('shi-2447', '集英殿春宴教坊詞', '', 'preface', None, '小序為教坊詞語，正文為口號。'),
    ('shi-2455', '', '', 'preface', '戲作賈梁道詩', '四庫本此首無獨立篇題，原篇題位置只有小序（開頭似有缺文），篇題暫用《全宋詩》題。'),
    ('shi-0862', '', '和子由', 'attached', '中秋見月和子由', '四庫本篇題前連有蘇轍原唱〈中秋見月寄子瞻〉全詩；篇題用《全宋詩》題。'),
    ('shi-2365', '', '題潭州徐氏春暉亭', 'attached', None, '四庫本篇題前連有〈次韻參寥寄少游〉〈謝曹子方惠新茶〉兩首的題目和正文。《全宋詩》把這兩首列為蘇軾「存目」（本站 shi-2790、shi-2741），全文分別收在釋元淨（辯才）〈和參寥寄秦少游〉、劉攽〈送曹輔奉議福建轉運判官〉其二名下，故本站不另收為蘇作（主人 2026-12-14 定：確定為蘇作者才獨立收錄）。'),
    ('shi-2492', '', '書辨才白雲堂壁', 'attached', None, '四庫本篇題前連有兩段他篇文字：「書深密伽陀……」實為黃庭堅〈寄黃龍清老三首〉（其一後兩句及其二、其三），〈過土山寨〉亦為黃庭堅詩。《全宋詩》把兩者列為蘇軾「存目」（本站 shi-2758、shi-2757），全文收在黃庭堅名下，故本站不另收為蘇作（主人 2026-12-14 定：確定為蘇作者才獨立收錄）。'),
]


def main():
    shi = json.load(open(P, encoding='utf-8'))
    by = {w['id']: w for w in shi}
    n = 0
    for wid, head, tail, kind, new, note in FIXES:
        w = by[wid]
        raw = w.get('title_raw') or w['title']
        h = head.strip()
        t = tail
        assert raw.startswith(h), (wid, 'head')
        core_tail = t.strip()
        assert raw.rstrip().endswith(core_tail), (wid, 'tail', raw[-20:])
        mid = raw[len(h):len(raw.rstrip()) - len(core_tail)] if core_tail else raw[len(h):]
        mid = mid.strip()
        if wid in ('shi-0463', 'shi-2121'):
            mid = raw[len(h):].strip()
        title = new or (h + (' ' if h and core_tail and not t.startswith(' ') else '') + t).strip()
        w['title_raw'] = raw
        w['title'] = title
        if kind == 'preface':
            w['subtitle'] = mid
            w.pop('title_attached', None)
        else:
            w['title_attached'] = mid
        w['title_note'] = ('四庫本篇題處連有小序，已移作小序。' if kind == 'preface' else '四庫本篇題處連有他篇文字，已移出，見下。') + (note or '')
        n += 1
    json.dump(shi, open(P, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('修正', n, '首')
    for wid, *_ in FIXES:
        w = by[wid]
        print(wid, w['title'], '|', (w.get('subtitle') or w.get('title_attached') or '')[:30])


if __name__ == '__main__':
    main()
