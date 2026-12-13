#!/usr/bin/env python3
"""四庫本卷一至三十二未收、而見於維基文庫《東坡全集》補遺的詩，改以補遺為底本。

主人 2026-12-13 定底本次序：朱本《東坡樂府》→ 四庫本《東坡全集》→《東坡全集》補遺 →《全宋詞》→《全宋詩》。
做法：補遺詩部分（目錄第 108–255 條）各頁正文連成一串；每首尚以全宋詩為底本的詩，以五字組投票找到它在補遺中的位置，
逐字對齊（統一異體後）八成以上對得上才算找到；正文照錄補遺原頁字與標點，全宋詩、Werneror 本異文列為校記。
執行順序：build_shi_siku.py、build_buyi.py 之後。
"""
import difflib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_dpqj_punct import index
from build_buyi import clean_body, START, CI_START, WS
from build_punct_wen import nchar
from variants_util import same

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUN = set('，。、；：？！「」『』（）《》〈〉…—·．')
MIN_COV = 0.8
QSS = '《全宋詩》（chinese-poetry 數據）'
WER = 'Werneror/Poetry 本'


def diffs(wit, base_n):
    wn = [nchar(c) for c in wit]
    sm = difflib.SequenceMatcher(None, base_n, wn, autojunk=False)
    return [(i1, i2, ''.join(wit[j1:j2])) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != 'equal']


def main():
    # 補遺詩部分連成一串：S 為字，SP 為 (頁, 頁內位置)
    pages, S, SP = {}, [], []
    for v, n, t in index():
        if v != 115 or not (START <= n < CI_START):
            continue
        f = os.path.join(ROOT, 'raw', 'dpqj_p', f'v115_{n:04d}.txt')
        if not os.path.exists(f):
            continue
        raw = open(f, encoding='utf8').read()
        if re.search(r'\{\{\s*(disambig|消歧義|versions)', raw, re.I):
            continue
        page = raw.split('\n', 1)[0].replace('#TITLE ', '')
        body, _ = clean_body(raw.split('\n', 1)[1])
        pages[n] = (page, body)
        for i, c in enumerate(body):
            if c not in PUN and not c.isspace():
                S.append(c); SP.append((n, i))
    SN = [nchar(c) for c in S]
    gpos = {}
    for k in range(len(SN) - 4):
        gpos.setdefault(''.join(SN[k:k + 5]), []).append(k)

    p = os.path.join(ROOT, 'data', 'shi.json')
    works = json.load(open(p, encoding='utf8'))
    n_ok = 0
    for w in works:
        if w.get('buyi') or w.get('siku'):
            continue
        if w.get('buyi_base') and w.get('text_qss'):  # 重跑時還原全宋詩文本
            w['text'] = w['text_qss']
        for k in ('text_qss', 'jiaoji', 'buyi_base', 'source_main'):
            w.pop(k, None)
        t = '\n'.join(w['text'])
        P = [c for c in t if c not in PUN and not c.isspace()]
        PN = [nchar(c) for c in P]
        if len(PN) < 8:
            continue
        votes = {}
        for k in range(len(PN) - 4):
            for q in gpos.get(''.join(PN[k:k + 5]), ()):
                votes[q - k] = votes.get(q - k, 0) + 1
        if not votes:
            continue
        off = max(votes.items(), key=lambda x: x[1])[0]
        lo, hi = max(0, off - 12), min(len(S), off + len(PN) + 12)
        WN = SN[lo:hi]
        sm = difflib.SequenceMatcher(None, WN, PN, autojunk=False)
        ops = sm.get_opcodes()
        matched = sum(b[4] - b[3] for b in ops if b[0] == 'equal')
        if matched / len(PN) < MIN_COV:
            continue
        eq = [b for b in ops if b[0] == 'equal']
        a0, a1 = lo + eq[0][1], lo + eq[-1][2]
        pg = SP[a0][0]
        if SP[a1 - 1][0] != pg:  # 跨頁不取
            continue
        page, body = pages[pg]
        s0, s1 = SP[a0][1], SP[a1 - 1][1] + 1
        while s1 < len(body) and body[s1] in PUN and body[s1] not in '「『（《〈':
            s1 += 1
        seg = body[s0:s1]
        # 補遺原頁私用區字（缺字），以全宋詩對應字補上
        for tag, i1, i2, j1, j2 in ops:
            if tag == 'replace' and i2 - i1 == j2 - j1:
                for d in range(i2 - i1):
                    c = S[lo + i1 + d]
                    if '\ue000' <= c <= '\uf8ff':
                        k = SP[lo + i1 + d][1] - s0
                        seg = seg[:k] + P[j1 + d] + seg[k + 1:]
                        S[lo + i1 + d] = P[j1 + d]; SN[lo + i1 + d] = nchar(P[j1 + d])
        lines = []
        for para in seg.split('\n'):
            lines += [x for x in re.findall(r'[^。？！]+[。？！」]*', para.strip()) if x.strip()]
        base_raw, base_n = S[a0:a1], SN[a0:a1]
        wer = list(P)
        for v in sorted(w.get('variants') or [], key=lambda v: -v['pos']):
            pos = v['pos']
            if ''.join(wer[pos:pos + len(v['base'])]) == v['base']:
                wer[pos:pos + len(v['base'])] = list(v['other'])
        notes = {}
        for name, wit in ((QSS, P), (WER, wer if w.get('source2') else None)):
            if wit is None:
                continue
            for i1, i2, y in diffs(wit, base_n):
                if same(''.join(base_raw[i1:i2]), y):
                    continue
                key = (i1, i2, ''.join(nchar(c) for c in y))
                ctx = ''.join(base_raw[max(0, i1 - 5):i1]) + '〔' + ''.join(base_raw[i1:i2]) + '〕' + ''.join(base_raw[i2:i2 + 5])
                if key in notes:
                    notes[key]['sources'].append(name)
                else:
                    notes[key] = {'siku': ''.join(base_raw[i1:i2]), 'other': y, 'sources': [name], 'context': ctx, 'pos': i1}
        w['text_qss'] = w['text']
        w['text'] = lines
        w['buyi_base'] = {'page': page, 'index': pg, 'coverage': round(matched / len(PN), 3)}
        w['jiaoji'] = [{k: x[k] for k in ('siku', 'other', 'sources', 'context')} for x in sorted(notes.values(), key=lambda x: x['pos'])]
        w['source_main'] = {'dataset': '維基文庫《東坡全集》補遺', 'vol': '補遺', 'url': WS + page}
        w['glyph_note'] = '正文照錄維基文庫《東坡全集》補遺原頁字形與標點'
        w['variants_status'] = '以補遺為準，他本異文列為校記（主人 2026-12-13 定底本次序）'
        n_ok += 1
    json.dump(works, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    rest = [w for w in works if not w.get('buyi') and not w.get('siku') and not w.get('buyi_base')]
    print('詩改從補遺', n_ok, '；仍以全宋詩為底本', len(rest), '；補遺校記',
          sum(len(w['jiaoji']) for w in works if w.get('buyi_base')))


if __name__ == '__main__':
    main()
