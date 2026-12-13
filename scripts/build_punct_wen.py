#!/usr/bin/env python3
"""文的標點：把維基文庫有標點本（raw/punct/）的標點按字對齊移到四庫本正文上。不自行斷句。

做法：兩本去標點、轉簡、統一常見異體後，以 difflib 逐字比對；只在兩本相同的字（或等長替換的異體字）之後移入標點。
四庫本整篇與來源相似度不足 0.85 者不採用，保持無標點並標記。正文用字一律照四庫本，不從來源改字。
輸出：data/wen.json 每篇加 text_punct（有標點各段，無則 null）、punct（來源、相似度、覆蓋率）。
執行順序：build_wen.py、build_dating_shiwen.py 之後。
"""
import difflib, glob, json, os, re, sys
import opencc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_dating_shiwen import VAR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T2S = opencc.OpenCC('t2s')
PUN = set('，。、；：？！「」『』（）《》〈〉…—·')
MIN_RATIO = 0.85


def nchar(c):
    return T2S.convert(c).translate(VAR)


def clean_wiki(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    for _ in range(3):
        s = re.sub(r'\{\{(?:YL|PN|專名號|書名號|ruby|\*)\|([^{}|]*)[^{}]*\}\}', r'\1', s)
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
    return out


def strip_p(s):
    return [(i, c) for i, c in enumerate(s) if c not in PUN and not c.isspace()]


def transfer(ours_paras, src):
    ours = '\n'.join(ours_paras)
    oc = [(i, c) for i, c in enumerate(ours) if c != '\n']
    sc = strip_p(src)
    a = [nchar(c) for _, c in oc]
    b = [nchar(c) for _, c in sc]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    ratio = sm.ratio()
    # 來源中每個字後面跟的標點
    after = {}
    for k, (pos, _) in enumerate(sc):
        nxt = sc[k + 1][0] if k + 1 < len(sc) else len(src)
        p = ''.join(ch for ch in src[pos + 1:nxt] if ch in PUN)
        if p:
            after[k] = p
    before0 = ''.join(ch for ch in src[:sc[0][0]] if ch in PUN) if sc else ''
    ins = {}
    matched = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):  # 等長替換多為異體字，逐字對應
            matched += i2 - i1 if tag == 'equal' else 0
            for d in range(i2 - i1):
                if j1 + d in after:
                    ins[oc[i1 + d][0]] = after[j1 + d]
    out = []
    for i, c in enumerate(ours):
        if i == 0 and before0 and sm.get_opcodes()[0][0] == 'equal':
            out.append(before0)
        out.append(c)
        if i in ins:
            out.append(ins[i])
    return ''.join(out).split('\n'), ratio, matched / max(1, len(oc))


def best_source(w, segs, index):
    ours = ''.join(nchar(c) for c in ''.join(w['text']))
    if len(ours) < 8:
        return None
    probe = {ours[k:k + 6] for k in range(0, max(1, len(ours) - 6), max(1, len(ours) // 12))}
    cands = {i for g in probe for i in index.get(g, ())}
    best = None
    for i in cands:
        src = segs[i][2]
        s_plain = ''.join(c for _, c in strip_p(src))
        if not (0.6 < len(s_plain) / len(ours) < 1.6):
            continue
        r = difflib.SequenceMatcher(None, ours, ''.join(nchar(c) for c in s_plain), autojunk=False).ratio()
        if not best or r > best[0]:
            best = (r, i)
    return best


def main():
    segs = segments()
    index = {}
    for i, (_, _, txt) in enumerate(segs):
        plain = ''.join(nchar(c) for _, c in strip_p(txt))
        for k in range(len(plain) - 5):
            index.setdefault(plain[k:k + 6], set()).add(i)
    p = os.path.join(ROOT, 'data', 'wen.json')
    works = json.load(open(p, encoding='utf8'))
    n = 0
    for w in works:
        w['text_punct'], w['punct'] = None, None
        b = best_source(w, segs, index)
        if not b or b[0] < MIN_RATIO:
            continue
        src_name, seg_title, src = segs[b[1]]
        paras, ratio, cover = transfer(w['text'], src)
        w['text_punct'] = paras
        w['punct'] = {'source': '維基文庫〈' + src_name + '〉' + ('（' + seg_title + '）' if seg_title != src_name else ''),
                      'url': 'https://zh.wikisource.org/wiki/' + src_name, 'ratio': round(ratio, 3), 'coverage': round(cover, 3)}
        n += 1
    json.dump(works, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print('標點來源段數', len(segs), '；文加標點', n, '/', len(works))


if __name__ == '__main__':
    main()
