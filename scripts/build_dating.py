#!/usr/bin/env python3
"""依朱祖謀《東坡樂府》編年本（彊村叢書本，Project Gutenberg #24028）為詞作繫年。

做法（只用書中明文，不憑記憶）：
1. 把朱本按條切分，記下卷次（卷一、卷二編年；卷三不編年）與編次。
2. 從每條的案語（紀年錄、王案、總案、案……）中抽出干支或年號紀年。
3. 朱本按年編次：案語只有一個年份者直接採用；有幾說者取與前後編次相合的一說，並標「存疑」；
   無案語者沿用前一條年份，標明「據朱本編次」。
4. 以首句比對，挂到 data/ci.json 的作品上；與題序推定的年份不合者標「存疑」並並列兩說。
執行順序：build_ci.py → build_dating.py → build_timeline.py
"""
import difflib
import json
import os
import re

import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T2S = opencc.OpenCC('t2s')
STEMS, BRANCHES = '甲乙丙丁戊己庚辛壬癸', '子丑寅卯辰巳午未申酉戌亥'
GZ = re.compile('([' + STEMS + '])([' + BRANCHES + '])')
ERAS = [(1056, '嘉祐'), (1064, '治平'), (1068, '熙寧'), (1078, '元豐'), (1086, '元祐'),
        (1094, '紹聖'), (1098, '元符'), (1101, '建中靖國')]
NUM = {'元': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
MARK = re.compile('紀年錄|紀年綠|王案|總案|案|編')
PUNCT = re.compile(r'[，。、；：？！“”‘’「」『』（）《》·・—…\s□]')


VARIANTS = str.maketrans('淸靑囘鄕颍爲衆竝衞羣', '清青回乡颖为众并卫群')


def norm(x):
    return PUNCT.sub('', T2S.convert(x).translate(VARIANTS))


def gz_year(stem, branch):
    si, bi = STEMS.index(stem), BRANCHES.index(branch)
    if si % 2 != bi % 2:
        return None
    k = next(k for k in range(60) if k % 10 == si and k % 12 == bi)
    ys = [y for y in range(1056, 1102) if (y - 4) % 60 == k]
    return ys[0] if ys else None


def years_in(note):
    found = []
    for start, era in ERAS:
        for m in re.finditer(era + '([元一二三四五六七八九十]{1,2})年', note):
            n = m.group(1)
            v = NUM[n] if len(n) == 1 else 10 + NUM.get(n[1], 0)
            found.append((m.start(), start + v - 1, m.group(0)))
    for m in GZ.finditer(note):
        y = gz_year(m.group(1), m.group(2))
        if y:
            found.append((m.start(), y, m.group(0)))
    found.sort()
    return found


def parse_zhu(path):
    s = open(path, encoding='utf8').read()
    s = s[s.index('東坡樂府卷一編年'):s.index('*** END')]
    vol, out, prev_cipai = None, [], None
    for e in re.split(r'\n\s*\n\s*\n', s):
        e = e.strip('\n')
        if not e.strip():
            continue
        m = re.match(r'東坡樂府卷(.)(不?編年)', e)
        if m:
            vol = (m.group(1), m.group(2))
            continue
        parts = re.split(r'\n\s*\n', e, maxsplit=1)
        head = parts[0].split('\n')
        cipai = head[0].strip()
        if len(parts) == 2:           # 詞牌／題目 + 空行 + 正文
            title, body = '\n'.join(head[1:]).strip(), parts[1]
        else:                         # 無題：詞牌後直接正文
            title, body = '', '\n'.join(head[1:])
        if cipai == '又':
            cipai = prev_cipai
        prev_cipai = cipai
        flat = body.replace('\n', '').replace('　', '')
        # 案語：從第一個案語標記起（跳過正文前 20 字，避免把正文中的字誤認）
        m2 = MARK.search(flat, 20)
        note = flat[m2.start():] if m2 else ''
        out.append({'vol': vol[0], 'dated': vol[1] == '編年', 'cipai': cipai, 'title': title,
                    'start': norm(flat[:24]), 'note': note, 'cands': years_in(note) if note else []})
    return out


def resolve(entries):
    """按編次決定年份。"""
    dated = [e for e in entries if e['dated']]
    # 先找每條的候選年份集合
    for e in dated:
        e['ys'] = sorted({c[1] for c in e['cands']})
    last = None
    for i, e in enumerate(dated):
        ys = e['ys']
        nxt = next((x['ys'] for x in dated[i + 1:] if len(x['ys']) == 1), None)
        if len(ys) == 1:
            e['year'], e['basis'] = ys[0], 'note'
        elif len(ys) > 1:
            lo = last or 1056
            hi = nxt[0] if nxt else 1101
            fit = [y for y in ys if lo <= y <= hi]
            e['year'] = (fit or ys)[0] if fit else min(ys, key=lambda y: abs(y - lo))
            e['basis'], e['disputed'] = 'note-multi', True
        else:
            e['year'], e['basis'] = last, 'order'
        last = e['year'] if e['year'] else last
    return entries


def main():
    entries = resolve(parse_zhu(os.path.join(ROOT, 'raw', 'gutenberg-24028.txt')))
    ci_path = os.path.join(ROOT, 'data', 'ci.json')
    ci = json.load(open(ci_path, encoding='utf8'))
    keys = [(norm(''.join(w['text_adopted_s']))[:24], norm(''.join(w['text_original']))[:24]) for w in ci]
    cps = [norm(w['text_original'] and w['cipai']) for w in ci]

    used, stats = set(), {'note': 0, 'note-multi': 0, 'order': 0, 'undated': 0, 'unmatched': 0, 'conflict': 0}
    for n, e in enumerate(entries):
        z = PUNCT.sub('', e['start'])[:16]
        best, br = None, 0
        for i, (k1, k2) in enumerate(keys):
            if i in used:
                continue
            r = max(difflib.SequenceMatcher(None, z, k1[:16]).ratio(), difflib.SequenceMatcher(None, z, k2[:16]).ratio())
            if r > br:
                best, br = i, r
        same_cp = best is not None and cps[best][:2] == norm(e['cipai'] or '')[:2]
        if br < 0.7 and not (same_cp and br >= 0.45):
            stats['unmatched'] += 1
            print('  朱本未匹配：', e['cipai'], e['start'][:12], round(br, 2))
            continue
        used.add(best)
        w = ci[best]
        vol = f'卷{e["vol"]}'
        w['zhu'] = {'vol': vol, 'order': n + 1, 'title': e['title'] or None, 'note': e['note'] or None}
        pre_year, pre_note = w.get('year'), w.get('year_note')
        if not e['dated']:
            stats['undated'] += 1
            if not pre_year:
                w['year_note'] = f'朱祖謀《東坡樂府》{vol}列入不編年'
            continue
        y = e['year']
        if e['basis'] == 'note-multi' and pre_year in e['ys']:
            y = pre_year  # 題序明載者優先
        if e['basis'] == 'order' and pre_year:
            same = pre_year == y
            note = pre_note + ('，與朱本編次相合' if same else f'；朱祖謀《東坡樂府》{vol}編次在{y}前後')
            w['year'], w['year_note'], w['year_basis'] = pre_year, note, '題序'
            w['year_disputed'] = not same
            w['year_alt'] = [] if same else [{'year': y, 'note': f'朱本{vol}編次'}]
            stats['order'] += 1
            continue
        if e['basis'] == 'note':
            src = next(c[2] for c in e['cands'] if c[1] == y)
            note = f'朱祖謀《東坡樂府》{vol}編年，案語作「{src}」'
        elif e['basis'] == 'note-multi':
            srcs = '、'.join(dict.fromkeys(c[2] for c in e['cands']))
            how = '與題序相合' if y == pre_year else '按朱本編次'
            note = f'朱祖謀《東坡樂府》{vol}編年，案語涉及{srcs}等年份，{how}取{y}' + ('' if y == pre_year else '，待審')
        else:
            note = f'朱祖謀《東坡樂府》{vol}編年，無案語，據朱本編次繫於{y}'
        stats[e['basis']] += 1
        w['year'], w['year_note'] = y, note
        w['year_basis'] = {'note': '朱本案語', 'note-multi': '朱本案語（數說）', 'order': '朱本編次'}[e['basis']]
        w['year_disputed'] = bool(e.get('disputed')) and y != pre_year  # 題序相合者不作存疑
        w['year_alt'] = []
        if pre_year and pre_year != y:
            w['year_disputed'] = True
            w['year_alt'].append({'year': pre_year, 'note': pre_note})
            stats['conflict'] += 1
        if e['basis'] == 'note-multi':
            w['year_alt'] += [{'year': c[1], 'note': f'朱本案語「{c[2]}」'} for c in e['cands'] if c[1] != y]
            # 去重
            seen, alts = set(), []
            for a in w['year_alt']:
                if a['year'] not in seen:
                    seen.add(a['year'])
                    alts.append(a)
            w['year_alt'] = alts

    for w in ci:
        w.setdefault('zhu', None)
        w.setdefault('year_basis', '題序' if w.get('year') else None)
        w.setdefault('year_alt', [])
    json.dump(ci, open(ci_path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(f'朱本 {len(entries)} 條；', stats, f'；已繫年 {sum(1 for w in ci if w["year"])} / {len(ci)}；'
          f'存疑 {sum(1 for w in ci if w["year_disputed"])}；朱本未收 {sum(1 for w in ci if not w["zhu"])}')


if __name__ == '__main__':
    main()
