#!/usr/bin/env python3
"""詩文補繫年（在 build_shi / build_wen 題目、篇首紀年之後執行）。

依據與標記（year_basis）：
1. 「王宗稷《年譜》」：篇題見於王譜某年條下。王譜「有／作／為某詩」之類視為作於是年；
   「按某某云」之類為王譜引作證據；同名多篇（如「祈雪祝文」）不據篇名繫年，未必作於是年，標「存疑」。泛稱書簡組（如「與陳季常九首」）不據篇名繫年。
2. 「篇末紀年」（文）：篇末四十字內有年號紀年（題跋多於篇末署年月）。
3. 「編次推定」（詩）：底本（chinese-poetry 全宋詩）大體按年編次。以 1、及題目紀年為錨點，
   先求最長不減子序列；不在其中的錨點標「存疑，與編次不合」。前後兩錨點同年者，其間各首繫於該年；
   不同年者，記「約某年至某年間」（year_range），不定年。
不據己意定年。執行順序：build_wang_nianpu.py 之後。
"""
import bisect, json, os, re, sys
import opencc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_ci import year_from_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T2S = opencc.OpenCC('t2s')
VAR = str.maketrans({'嵗': '岁', '歳': '岁', '夘': '卯', '恵': '惠', '㳺': '游', '逰': '游', '遊': '游', '従': '从', '巻': '卷',
                     '髙': '高', '宻': '密', '黃': '黄', '㑹': '会', '厯': '历', '寜': '宁', '栢': '柏', '乆': '久', '脩': '修',
                     '徳': '德', '竒': '奇', '畧': '略', '㫖': '旨', '䑓': '台', '臺': '台', '浄': '净', '韵': '韵'})
MINE = {'王宗稷《年譜》', '篇末紀年', '編次推定'}


def norm(s):
    return T2S.convert(s or '').translate(VAR)


def core(title):
    s = norm(title)
    s = re.sub(r'[（(][^）)]*[）)]', '', s)
    s = re.sub(r'\s*其[一二三四五六七八九十]+$', '', s).strip()
    s = re.sub(r'(并引|并叙|并序|有引|有序)$', '', s)
    s = re.sub(r'[一二三四五六七八九十]+首$', '', s)
    s = re.sub(r'(诗)$', '', s)
    return s


def wang_paras():
    tl = json.load(open(os.path.join(ROOT, 'data', 'timeline.json'), encoding='utf8'))
    return [(t['year'], ''.join(t['wang']['text']), norm(''.join(t['wang']['text']))) for t in tl if t.get('wang')]


CITE_BEFORE = re.compile(r'(按|考|以)[^有作为写]{0,6}$')


def wang_match(title, paras, kind):
    c = core(title)
    if len(c) < 4:
        return None
    if kind == 'wen' and (re.search(r'[一二三四五六七八九十]+首', norm(title)) or re.fullmatch(r'(与|答|上|谢)\S{1,5}', c)):
        return None
    found = []
    for y, raw, p in paras:
        for m in re.finditer(re.escape(c), p):
            if m.end() < len(p) and p[m.end()] not in '诗词赋记书铭文序说赞跋颂表状疏启论传引叙云曰有及又并二三四五六七八九十一首绝之等是，。':
                continue  # 只是更長篇名的開頭，不算
            before = p[max(0, m.start() - 10):m.start()]
            after = p[m.end():m.end() + 3]
            cite = bool(CITE_BEFORE.search(before)) or bool(re.match(r'(诗|赋|记|书|铭|文|序)?(云|曰|考之|观之)', after))
            ctx = raw[max(0, m.start() - 12):min(len(raw), m.end() + 12)]
            found.append((y, cite, ctx))
    if not found:
        return None
    years = sorted({f[0] for f in found})
    comp = [f for f in found if not f[1]]
    if len({f[0] for f in comp}) == 1:
        y, _, ctx = comp[0]
        return y, False, f'王譜{y}年條：「…{ctx}…」'
    y, _, ctx = found[0]
    return y, True, f'王譜{y}年條引作證據：「…{ctx}…」，未必作於是年' + (f'；另見 {years}' if len(years) > 1 else '')


def reset(w):
    if w.get('year_basis') in MINE:
        w.update(year=None, year_note=None, year_basis=None, year_disputed=False)
    w.pop('year_range', None)
    w['year_alt'] = [a for a in (w.get('year_alt') or []) if not (isinstance(a, dict) and a.get('basis') in MINE)]


def lnds(seq):
    """最長不減子序列，回傳所選下標。"""
    tails, tails_i, prev = [], [], [-1] * len(seq)
    for i, v in enumerate(seq):
        k = bisect.bisect_right(tails, v)
        if k == len(tails):
            tails.append(v); tails_i.append(i)
        else:
            tails[k] = v; tails_i[k] = i
        prev[i] = tails_i[k - 1] if k else -1
    out, i = [], tails_i[-1] if tails_i else -1
    while i >= 0:
        out.append(i); i = prev[i]
    return set(out)


def main():
    paras = wang_paras()
    stats = {}
    for kind in ['shi', 'wen']:
        p = os.path.join(ROOT, 'data', kind + '.json')
        works = json.load(open(p, encoding='utf8'))
        buyi = [w for w in works if w.get('buyi')]  # 補遺篇目由 build_buyi.py 另行繫年，此處不動
        works = [w for w in works if not w.get('buyi')]
        groups = {}  # 同一核心篇名下不同的「組」（其一、其二……算同一組）
        for w in works:
            groups.setdefault(core(w['title']), set()).add(re.sub(r'\s*其[一二三四五六七八九十]+$', '', w['title']))
        tcount = {k: len(v) for k, v in groups.items()}
        c = {'王譜': 0, '王譜存疑': 0, '篇末': 0, '編次': 0, '區間': 0, '錨點不合': 0}
        for w in works:
            reset(w)
            m = wang_match(w['title'], paras, kind) if tcount[core(w['title'])] == 1 else None  # 同名多篇不據篇名繫年
            if m:
                y, doubt, note = m
                if w.get('year'):
                    if y != w['year']:
                        w['year_alt'].append({'year': y, 'basis': '王宗稷《年譜》', 'note': note})
                else:
                    w.update(year=y, year_basis='王宗稷《年譜》', year_note=note, year_disputed=doubt)
                    c['王譜存疑' if doubt else '王譜'] += 1
            if kind == 'wen' and not w.get('year'):
                tail = ''.join(w['text'])[-40:]
                y, note = year_from_text(T2S.convert(tail))
                if y and '干支' not in (note or ''):
                    w.update(year=y, year_basis='篇末紀年', year_note=note.replace('題序', '篇末'), year_disputed=False)
                    c['篇末'] += 1
        if kind == 'shi':
            anchors = [(i, w['year']) for i, w in enumerate(works) if w.get('year') and not w.get('year_disputed')]
            keep = lnds([y for _, y in anchors])
            good = []
            for k, (i, y) in enumerate(anchors):
                if k in keep:
                    good.append((i, y))
                else:
                    w = works[i]
                    w['year_disputed'] = True
                    w['year_note'] = (w.get('year_note') or '') + '；與底本編次前後各首不合，存疑'
                    c['錨點不合'] += 1
            for (i1, y1), (i2, y2) in zip(good, good[1:]):
                a, b = works[i1]['title'], works[i2]['title']
                for j in range(i1 + 1, i2):
                    w = works[j]
                    if w.get('year'):
                        continue
                    if y1 == y2:
                        w.update(year=y1, year_basis='編次推定', year_disputed=False,
                                 year_note=f'底本編次在〈{a}〉與〈{b}〉之間，二詩皆繫{y1}年')
                        c['編次'] += 1
                    else:
                        w['year_range'] = [y1, y2]
                        w['year_note'] = f'底本編次在〈{a}〉（{y1}）與〈{b}〉（{y2}）之間，約作於 {y1}–{y2} 年間'
                        w['year_basis'] = None
                        c['區間'] += 1
        json.dump(works + buyi, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
        stats[kind] = c
        print(kind, c, '已繫年', sum(1 for w in works if w.get('year')), '/', len(works),
              '存疑', sum(1 for w in works if w.get('year') and w.get('year_disputed')))


if __name__ == '__main__':
    main()
