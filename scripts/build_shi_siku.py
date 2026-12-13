#!/usr/bin/env python3
"""詩改以四庫本《東坡全集》（卷一至三十二）為底本。主人 2026-12-13 決定：凡四庫本所有者，正文一律從四庫本，他本異文作校記「《某集》又作……」。

做法：
- 四庫本卷一至三十二（raw/dpqj，維基文庫四庫原文，無標點）去掉篇題標記、自注，連成一串；
- 每首全宋詩（chinese-poetry）以五字組投票找到它在四庫本中的位置，再逐字對齊（轉簡、統一異體後比對），全宋詩的字有八成以上對得上才算找到；
- 正文用四庫本的字（照錄四庫字形），標點、分行按對齊從全宋詩移入；
- 全宋詩、Werneror/Poetry 兩本與四庫本不同之處（不計同字異體）列為校記；
- 找不到的詩維持全宋詩為底本，另列清單（reports/non_siku_works.csv，由 export_non_siku.py 輸出）。
執行順序：build_shi.py 之後、build_dating_shiwen.py 之前（不改編號與次序）。
"""
import difflib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_wen import clean
from build_punct_wen import nchar
from variants_util import same

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUN = set('，。、；：？！「」『』（）《》〈〉…—·')
MIN_COV = 0.8
QSS = '《全宋詩》（chinese-poetry 數據）'
WER = 'Werneror/Poetry 本'


def stream():
    chars, where = [], []
    for vol in list(range(1, 33)) + [115]:  # 卷一百十五卷首有春帖子詞、端午帖子詞
        s = open(os.path.join(ROOT, 'raw', 'dpqj', f'{vol:03d}.txt'), encoding='utf8').read()
        s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
        started = False
        for raw in s.split('\n'):
            if 'SKQS header' in raw or ('欽定四庫全書' in raw and len(raw) < 30):
                continue
            if re.search(r'東坡全集[巻卷]', raw):
                started = True; continue
            if not started:
                continue
            raw = re.sub(r'\{\{SK anchor\|[^}]*\}\}', '', raw)
            t, _ = clean(raw, notes_paren=False)
            for c in t:
                if c not in PUN and not c.isspace():
                    chars.append(c); where.append(vol)
            chars.append('\n'); where.append(vol)  # 行界，不參與比對
    return chars, where


def plain(s):
    return [c for c in s if c not in PUN and not c.isspace()]


def diffs(wit, siku_raw, siku_n):
    """wit: 他本原字列；回傳與四庫本不同處 [(四庫起, 四庫止, 他本字)]（不計同字異體）。"""
    wn = [nchar(c) for c in wit]
    sm = difflib.SequenceMatcher(None, siku_n, wn, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != 'equal':
            out.append((i1, i2, ''.join(wit[j1:j2])))
    return out


def main():
    chars, where = stream()
    idx_map = [k for k, c in enumerate(chars) if c != '\n']
    S = [chars[k] for k in idx_map]
    SN = [nchar(c) for c in S]
    gpos = {}
    for k in range(len(SN) - 4):
        gpos.setdefault(''.join(SN[k:k + 5]), []).append(k)
    p = os.path.join(ROOT, 'data', 'shi.json')
    works = json.load(open(p, encoding='utf8'))
    n_ok = 0
    for w in works:
        if w.get('buyi'):
            continue
        for k in ('text_qss', 'siku', 'jiaoji'):
            w.pop(k, None)
        t = '\n'.join(w['text'])
        sc = [(i, c) for i, c in enumerate(t) if c not in PUN and c != '\n' and not c.isspace()]
        P = [c for _, c in sc]
        PN = [nchar(c) for c in P]
        if len(PN) < 8:
            continue
        votes = {}
        for k in range(len(PN) - 4):
            g = ''.join(PN[k:k + 5])
            ps = gpos.get(g, ())
            if len(ps) > 30:
                continue
            for q in ps:
                votes[q - k] = votes.get(q - k, 0) + 1
        if not votes:
            continue
        off = max(votes.items(), key=lambda x: x[1])[0]
        lo, hi = max(0, off - 12), min(len(S), off + len(PN) + 12)
        W, WN = S[lo:hi], SN[lo:hi]
        sm = difflib.SequenceMatcher(None, WN, PN, autojunk=False)
        blocks = [b for b in sm.get_opcodes() if b[0] == 'equal' or (b[0] == 'replace' and b[2] - b[1] == b[4] - b[3])]
        matched = sum(b[4] - b[3] for b in blocks if b[0] == 'equal')
        if matched / len(PN) < MIN_COV:
            continue
        eq = [b for b in sm.get_opcodes() if b[0] == 'equal']
        a0, a1 = eq[0][1], eq[-1][2]  # 四庫本對應範圍
        # 標點、分行移入
        after = {}
        for k, (pos, _) in enumerate(sc):
            nxt = sc[k + 1][0] if k + 1 < len(sc) else len(t)
            seg = ''.join(ch for ch in t[pos + 1:nxt] if ch in PUN or ch == '\n')
            if seg:
                after[k] = seg
        ins = {}
        for tag, i1, i2, j1, j2 in blocks:
            for d in range(i2 - i1):
                if j1 + d in after:
                    ins[i1 + d] = after[j1 + d]
        out = []
        for i in range(a0, a1):
            out.append(W[i])
            if i in ins:
                out.append(ins[i])
        if a1 - 1 not in ins and sc and (len(sc) - 1) in after:
            out.append(after[len(sc) - 1].replace('\n', ''))
        lines = [l for l in ''.join(out).split('\n') if l.strip()]
        siku_raw, siku_n = W[a0:a1], WN[a0:a1]
        # 校記：全宋詩、Werneror
        wer = list(P)
        for v in sorted(w.get('variants') or [], key=lambda v: -v['pos']):
            pos = v['pos']
            if ''.join(wer[pos:pos + len(v['base'])]) == v['base']:
                wer[pos:pos + len(v['base'])] = list(v['other'])
        notes = {}
        for name, wit in ((QSS, P), (WER, wer if w.get('source2') else None)):
            if wit is None:
                continue
            for i1, i2, y in diffs(wit, siku_raw, siku_n):
                if same(''.join(siku_raw[i1:i2]), y):
                    continue
                key = (i1, i2, ''.join(nchar(c) for c in y))
                ctx = ''.join(siku_raw[max(0, i1 - 5):i1]) + '〔' + ''.join(siku_raw[i1:i2]) + '〕' + ''.join(siku_raw[i2:i2 + 5])
                if key in notes:
                    notes[key]['sources'].append(name)
                else:
                    notes[key] = {'siku': ''.join(siku_raw[i1:i2]), 'other': y, 'sources': [name], 'context': ctx, 'pos': i1}
        jj = sorted(notes.values(), key=lambda x: x['pos'])
        w['text_qss'] = w['text']
        w['text'] = lines
        w['siku'] = {'vol': f'卷{where[idx_map[lo + a0]]}', 'raw': ''.join(siku_raw), 'coverage': round(matched / len(PN), 3)}
        w['jiaoji'] = [{'siku': x['siku'], 'other': x['other'], 'sources': x['sources'], 'context': x['context']} for x in jj]
        w['source_main'] = {'dataset': '維基文庫《東坡全集》四庫全書本', 'vol': w['siku']['vol'],
                            'url': 'https://zh.wikisource.org/wiki/東坡全集_(四庫全書本)/卷%03d' % where[idx_map[lo + a0]]}
        w['glyph_note'] = '正文照錄四庫本字形；標點、分行據全宋詩對齊移入'
        w['variants_status'] = '以四庫本為準，他本異文列為校記（主人 2026-12-13 決定）'
        n_ok += 1
    json.dump(works, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print('詩改從四庫本', n_ok, '/', sum(1 for w in works if not w.get('buyi')), '；校記', sum(len(w.get('jiaoji') or []) for w in works),
          '條，涉及', sum(1 for w in works if w.get('jiaoji')), '首')


if __name__ == '__main__':
    main()
