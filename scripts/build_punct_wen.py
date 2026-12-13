#!/usr/bin/env python3
"""文的標點：把維基文庫有標點本（raw/punct/）的標點按字對齊移到四庫本正文上。不自行斷句。

做法：兩本去標點、轉簡、統一常見異體後，以 difflib 逐字比對；只在兩本相同的字（或等長替換的異體字）之後移入標點。
每段來源先以三字組找出四庫本中最可能包含它的篇（志林各條、選本單篇可能只是四庫本某篇的一部分），
對齊後來源有八成五以上的字對得上才採用；一篇可由幾段來源合成，未覆蓋的部分保持無標點。正文用字一律照四庫本，不從來源改字。
輸出：data/wen.json 每篇加 text_punct（有標點各段，無則 null）、punct（來源、相似度、覆蓋率）。
執行順序：build_wen.py、build_dating_shiwen.py 之後。
"""
import difflib, glob, json, os, re, sys
import opencc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_dating_shiwen import VAR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T2S = opencc.OpenCC('t2s')
PUN = set('，。、；：？！「」『』（）《》〈〉…—·．')
MIN_RATIO = 0.85


def nchar(c):
    return T2S.convert(c).translate(VAR)


def clean_wiki(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'-\{([^{}]*)\}-', r'\1', s)  # 繁簡轉換標記
    m = re.search(r'<onlyinclude>(.*?)</onlyinclude>', s, re.S)
    if m:  # 只取正文，不取頁末題記、注
        s = m.group(1)
    s = re.sub(r'\{\{\*\|[^{}]*\}\}', '', s)  # 校注
    s = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    for _ in range(3):
        s = re.sub(r'\{\{(?:YL|PN|專名號|書名號|ProperNoun|WavyBookMark|另|ruby|lang|r)\|([^{}|]*)[^{}]*\}\}', r'\1', s)
        s = re.sub(r'\{\{[^{}]*\}\}', '', s)
    s = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r"'{2,}|<[^>]+>", '', s)
    return s


def segments():
    """回傳 [(來源名, 標題, 有標點全文)]；志林按 ===小題=== 分條。"""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'raw', 'punct', '*.txt'))):
        raw = open(f, encoding='utf8').read()
        title = raw.split('\n', 1)[0].replace('#TITLE ', '')
        body = raw.split('\n', 1)[1]
        if os.path.basename(f) == 'author.txt':
            continue
        if 'zhilin' in f:
            parts = re.split(r'\n=+\s*([^=\n]+?)\s*=+\n', body)
            for k in range(1, len(parts) - 1, 2):
                txt = clean_wiki(parts[k + 1]).strip()
                if len(txt) > 10:
                    out.append((title, clean_wiki(parts[k]).strip(), txt))
        else:
            body = re.sub(r'^==[^=\n]*(注|註|參見|参见|外部)[^=\n]*==.*', '', body, flags=re.S | re.M)
            seg = '東坡志林' if os.path.basename(f).startswith('zl') else title
            out.append((title, seg, clean_wiki(body).strip()))
    # 維基文庫〈東坡全集〉有標點本：按四庫本卷次分頁，文在卷33–115（詩另有全宋詩標點，不取）
    # 目錄卷一百十五之後另有「補遺」（四庫本以外，詩文混編），抓取時併入 v115 第 108 條以後，此處分開、不限卷次
    for f in sorted(glob.glob(os.path.join(ROOT, 'raw', 'dpqj_p', 'v*.txt'))):
        vol, num = int(os.path.basename(f)[1:4]), int(os.path.basename(f)[5:9])
        if vol < 33:
            continue
        raw = open(f, encoding='utf8').read()
        title = raw.split('\n', 1)[0].replace('#TITLE ', '')
        body = raw.split('\n', 1)[1] if '\n' in raw else ''
        coll = '東坡全集·補遺' if vol == 115 and num >= 108 else '東坡全集·卷%d' % vol
        out.append((title, coll, clean_wiki(body).strip()))
    return out


def strip_p(s):
    return [(i, c) for i, c in enumerate(s) if c not in PUN and not c.isspace()]


def norm_chars(s):
    return [(i, nchar(c)) for i, c in enumerate(s) if c not in PUN and not c.isspace()]


def seg_inserts(work_text, src):
    """把一段來源（可能只對應四庫本某篇的一部分）對齊到該篇，回傳 (插入表, 來源覆蓋率, 該篇被覆蓋的字位)。"""
    oc = norm_chars(work_text)
    sc = norm_chars(src)
    a = [c for _, c in oc]
    b = [c for _, c in sc]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    after = {}
    for k, (pos, _) in enumerate(sc):
        nxt = sc[k + 1][0] if k + 1 < len(sc) else len(src)
        p = ''.join(ch for ch in src[pos + 1:nxt] if ch in PUN)
        if p:
            after[k] = p
    ins, covered, matched = {}, set(), 0
    blocks = [op for op in sm.get_opcodes() if op[0] == 'equal' or (op[0] == 'replace' and op[2] - op[1] == op[4] - op[3])]
    for tag, i1, i2, j1, j2 in blocks:
        matched += j2 - j1  # 相同字及等長替換（多為異體）
        for d in range(i2 - i1):
            covered.add(oc[i1 + d][0])
            if j1 + d in after:
                ins[oc[i1 + d][0]] = after[j1 + d]
    # 異文：首尾對上的範圍內，兩本不同且不只是同字異體之處
    from variants_util import same
    ops = sm.get_opcodes()
    eqs = [k for k, op in enumerate(ops) if op[0] == 'equal']
    dif = []
    if eqs:
        for tag, i1, i2, j1, j2 in ops[eqs[0]:eqs[-1] + 1]:
            if tag == 'equal':
                continue
            x = ''.join(work_text[oc[i][0]] for i in range(i1, i2))
            y = ''.join(src[sc[j][0]] for j in range(j1, j2))
            if same(x, y):
                continue
            p0 = oc[i1][0] if i1 < len(oc) else len(work_text)
            p1 = oc[i2 - 1][0] + 1 if i2 > i1 else p0
            ctx = work_text[max(0, p0 - 6):p0].replace('\n', '') + '〔' + x + '〕' + work_text[p1:p1 + 6].replace('\n', '')
            dif.append({'siku': x, 'other': y, 'context': ctx})
    seg_inserts.last_diffs = dif
    return ins, matched / max(1, len(b)), covered


def grams(s, n=3):
    return {s[k:k + n] for k in range(len(s) - n + 1)}


def main():
    segs = segments()
    p = os.path.join(ROOT, 'data', 'wen.json')
    allw = json.load(open(p, encoding='utf8'))
    works = [w for w in allw if not w.get('buyi')]  # 補遺篇目照錄原頁標點，不在此處理
    wtext = ['\n'.join(w['text']) for w in works]
    wplain = [''.join(c for _, c in norm_chars(t)) for t in wtext]
    gidx = {}
    for i, t in enumerate(wplain):
        for g in grams(t):
            gidx.setdefault(g, set()).add(i)
    per = {}  # 篇 -> [(插入表, 覆蓋字位, 來源)]
    report = []
    for name, seg_title, src in segs:
        sp = ''.join(c for _, c in norm_chars(src))
        if len(sp) < 10:
            continue
        cnt = {}
        for g in grams(sp):
            for i in gidx.get(g, ()):
                cnt[i] = cnt.get(i, 0) + 1
        best = None
        mv = re.match(r'東坡全集·卷(\d+)', seg_title)
        if mv:  # 同卷優先
            same = {i: c for i, c in cnt.items() if works[i].get('vol') == '卷' + mv.group(1)}
            if same:
                cnt = same
        for i, _ in sorted(cnt.items(), key=lambda x: -x[1])[:5]:
            ins, cov, covered = seg_inserts(wtext[i], src)
            if not best or cov > best[1]:
                best = (i, cov, ins, covered, seg_inserts.last_diffs)
        ok = best and best[1] >= MIN_RATIO
        report.append({'source': name, 'collection': seg_title, 'match': works[best[0]]['id'] if ok else None,
                       'title': works[best[0]]['title'] if best else None, 'coverage': round(best[1], 3) if best else 0})
        if ok:
            per.setdefault(best[0], []).append((best[2], best[3], name, seg_title, best[4]))
    n = 0
    for i, w in enumerate(works):
        w['text_punct'], w['punct'], w['jiaoji'] = None, None, None
        if i not in per:
            continue
        ins, covered, srcs, jj = {}, set(), [], []
        for a, c, name, seg_title, dif in per[i]:
            ins.update(a); covered |= c; srcs.append((name, seg_title))
            coll = '《東坡全集》維基文庫標點本' if seg_title.startswith('東坡全集') else ('《東坡志林》' if '志林' in seg_title else '維基文庫〈' + name + '〉')
            for d in dif:
                jj.append({**d, 'sources': [coll]})
        w['jiaoji'] = jj or None
        t = wtext[i]
        out = []
        for k, ch in enumerate(t):
            out.append(ch)
            if k in ins:
                out.append(ins[k])
        nchars = len([c for c in t if c != '\n'])
        # 兩段來源或來源有缺字時偶見標點相連（如「。，」），只留第一個
        w['text_punct'] = re.sub(r'([，。；：？！、])[，。；：？！、]+', r'\1', ''.join(out)).split('\n')
        w['punct'] = {'sources': [{'name': '維基文庫〈' + nm + '〉' + ('（' + st + '）' if st != nm else ''),
                                   'url': 'https://zh.wikisource.org/wiki/' + nm} for nm, st in srcs],
                      'coverage': round(len(covered) / max(1, nchars), 3)}
        n += 1
    json.dump(works + [w for w in allw if w.get('buyi')], open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(report, open(os.path.join(ROOT, 'reports', 'punct_sources.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('標點來源段數', len(report), '；對上', sum(1 for r in report if r['match']), '；文加標點', n, '/', len(works))


if __name__ == '__main__':
    main()
