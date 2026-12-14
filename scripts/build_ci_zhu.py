#!/usr/bin/env python3
"""詞改以朱祖謀《東坡樂府》（彊村叢書編年本，Project Gutenberg #24028）為底本（主人 2026-12-13 決定）。
- 朱本所收者：正文用朱本的字（照錄朱本字形），標點、分行從全宋詞（chinese-poetry）逐字對齊移入；朱本正文後的校語、案語照錄。
- 朱本所無者：有維基文庫《東坡全集》補遺本者以補遺為底本（連其標點），否則仍以全宋詞為底本。
- 其他本子（全宋詞、Werneror/Poetry、補遺）與底本不同處列為校記「某本又作……」；同字異體不出校。
執行順序：build_ci、build_dating、build_buyi、compare_ci_buyi 之後。
"""
import difflib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_punct_wen import nchar
from variants_util import same
from build_buyi import clean_body

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUN = set('，。、；：？！「」『』（）《》〈〉…—·．.,;:?!')
ZHU = '朱祖謀《東坡樂府》'
QSC = '《全宋詞》（chinese-poetry 數據）'
WER = 'Werneror/Poetry 本'
BUYI = '《東坡全集》補遺（維基文庫）'


def zhu_bodies():
    s = open(os.path.join(ROOT, 'raw', 'gutenberg-24028.txt'), encoding='utf8').read()
    s = s[s.index('東坡樂府卷一編年'):s.index('*** END')]
    out = []
    for e in re.split(r'\n\s*\n\s*\n', s):
        e = e.strip('\n')
        if not e.strip() or re.match(r'東坡樂府卷', e):
            continue
        parts = re.split(r'\n\s*\n', e, maxsplit=1)
        head = parts[0].split('\n')
        body = parts[1] if len(parts) == 2 else '\n'.join(head[1:])
        # Gutenberg 本以「？」標原書無法錄入之字，改作 □；半形空格（校語前）去掉
        out.append(body.replace('\n', '').replace('　', '').replace(' ', '').replace('？', '□'))
    return out


MARK = r'元本|毛本|傅本|曾本|宋本|紀年錄|紀年綠|王案|總案|詩集|右[一二三四五六七八九十]+首'
# 朱本集句詞於每句下以小字注出處詩人；Gutenberg 本排成正文同行，須分出
JIJU_POETS = ['劉禹錫', '李商隱', '白居易', '杜牧', '杜甫', '許渾', '吳融', '鄭谷', '韓偓', '韓愈', '崔塗', '李白', '王維', '溫庭筠', '杜荀鶴', '羅隱', '元稹', '劉長卿']


def split_jiju(flat):
    """朱本集句詞：正文每句後緊接出處詩人名。回傳（去掉詩人名的正文＋其後校語, [(句, 詩人)]）；非集句回傳 (flat, None)。"""
    m = re.search(MARK, flat)
    body, tail = (flat[:m.start()], flat[m.start():]) if m else (flat, '')
    pat = '|'.join(JIJU_POETS)
    hits = list(re.finditer(pat, body))
    if len(hits) < 4 or hits[-1].end() != len(body):  # 集句詞句句有注，且末句之後即為注
        return flat, None
    out, pairs, k = [], [], 0
    for h in hits:
        seg = body[k:h.start()]
        if seg:
            pairs.append([seg[2:] if len(seg) == 9 else seg, h.group(0)])  # 「二字句＋七字句」，二字為東坡自作
            out.append(seg)
        k = h.end()
    return ''.join(out) + tail, pairs


def stanza_punct(body, ins):
    """雙調詞下闋整段對不上全宋詞（如全宋詞所收為毛本異文），沒有標點：上下闋字數相同時，按上闋的斷句補上。"""
    n = len(body)
    S = n // 2
    if n % 2 or S < 10:
        return ins, False
    first = {i: v for i, v in ins.items() if i < S - 1}
    if len(first) < 3 or any(i >= S for i in ins):
        return ins, False
    ins = {i: v for i, v in ins.items() if i < S}
    ins.setdefault(S - 1, '。\n')
    for i in range(S):
        if i in ins:
            ins[i + S] = ins[i]
    return ins, True


def chars(t):
    return [(i, c) for i, c in enumerate(t) if c not in PUN and not c.isspace()]


def rebase(base, src):
    """base：底本字串（無標點）；src：有標點、以 \\n 分行的文本。回傳 (底本字加標點分行後的各行, 對上比例, 底本被覆蓋的末位)。"""
    sc = chars(src)
    B = [c for c in base]
    sm = difflib.SequenceMatcher(None, [nchar(c) for c in B], [nchar(c) for _, c in sc], autojunk=False)
    after = {}
    for k, (pos, _) in enumerate(sc):
        nxt = sc[k + 1][0] if k + 1 < len(sc) else len(src)
        seg = ''.join(ch for ch in src[pos + 1:nxt] if ch in PUN or ch == '\n')
        if seg:
            after[k] = seg
    ins, matched, last, placed = {}, 0, -1, 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            if tag == 'equal':
                matched += i2 - i1
            last = max(last, i2 - 1)
            for d in range(i2 - i1):
                if j1 + d in after:
                    ins[i1 + d] = after[j1 + d]
    rebase.lost = len(after) - len(ins)  # 來源有標點、但所附的字在底本對不上，沒能移入的標點數
    return ins, matched / max(1, len(sc)), last


def notes_against(base, witnesses):
    """witnesses: [(本名, 文本)]。回傳校記。"""
    bn = [nchar(c) for c in base]
    notes = {}
    for name, txt in witnesses:
        if not txt:
            continue
        W = [c for _, c in chars(txt)]
        sm = difflib.SequenceMatcher(None, bn, [nchar(c) for c in W], autojunk=False)
        ops = sm.get_opcodes()
        eqs = [k for k, op in enumerate(ops) if op[0] == 'equal']
        if not eqs:
            continue
        for tag, i1, i2, j1, j2 in ops[eqs[0]:eqs[-1] + 1]:  # 首尾多出的小序、題記不計
            if tag == 'equal':
                continue
            x, y = ''.join(base[i1:i2]), ''.join(W[j1:j2])
            if same(x, y):
                continue
            key = (i1, i2, ''.join(nchar(c) for c in y))
            if key in notes:
                if name not in notes[key]['sources']:
                    notes[key]['sources'].append(name)
            else:
                ctx = ''.join(base[max(0, i1 - 5):i1]) + '〔' + x + '〕' + ''.join(base[i2:i2 + 5])
                notes[key] = {'siku': x, 'other': y, 'sources': [name], 'context': ctx, 'pos': i1}
    return [{k: v for k, v in n.items() if k != 'pos'} for n in sorted(notes.values(), key=lambda n: n['pos'])]


def main():
    p = os.path.join(ROOT, 'data', 'ci.json')
    ci = json.load(open(p, encoding='utf8'))
    bodies = zhu_bodies()
    rep = json.load(open(os.path.join(ROOT, 'reports', 'buyi.json'), encoding='utf8'))
    buyi_page = {}
    for r in rep:
        if r['status'] == '重出' and (r.get('match') or '').startswith('ci-') and r['match'] not in buyi_page:
            raw = open(os.path.join(ROOT, 'raw', 'dpqj_p', f'v115_{r["n"]:04d}.txt'), encoding='utf8').read()
            page = raw.split('\n', 1)[0].replace('#TITLE ', '')
            body, _ = clean_body(raw.split('\n', 1)[1])
            buyi_page[r['match']] = (page, body)
    stats = {'朱本': 0, '補遺': 0, '全宋詞': 0, '標點有缺': 0}
    for w in ci:
        if w.get('buyi'):
            continue
        for k in ('jiaoji', 'zhu_jiao', 'source_main', 'text_cur', 'punct_note', 'punct_by_cipai', 'punct_by_stanza'):
            w.pop(k, None)
        # 全宋詞原文只在第一次執行時取（build_ci 剛產出時），之後存於 text_qsc_src，重跑不受已改正文污染
        if 'text_qsc_src' not in w:
            w['text_qsc_src'] = w.get('text_base') or w['text']
            w['text_wer_src'] = w['text'] if w.get('source2') else None
        qsc = '\n'.join(w['text_qsc_src'])                          # 全宋詞（底本 chinese-poetry 轉繁）
        wer = '\n'.join(w['text_wer_src']) if w.get('text_wer_src') else None  # 原定本＝校本讀法
        bp = buyi_page.get(w['id'])
        w['text_qsc'] = w['text_qsc_src']
        w.pop('jiju', None)
        base_name = None
        if w.get('zhu'):
            flat = bodies[w['zhu']['order'] - 1]
            flat, jiju = split_jiju(flat)
            if jiju:
                w['jiju'] = jiju
            ins, cov, last = rebase(flat, qsc)
            if cov >= 0.6:
                nq = len(chars(qsc))
                mk = [m.start() for m in re.finditer(MARK, flat) if m.start() >= 0.8 * nq]
                if mk and mk[0] <= last:  # 對齊誤入校語，截在第一個校語標記前
                    last = mk[0] - 1
                    ins = {i: v for i, v in ins.items() if i <= last}
                body = flat[:last + 1]
                tail = flat[last + 1:]
                m = re.search(r'元本|毛本|傅本|曾本|宋本|詩集|一作|王案|紀年錄|紀年綠|總案|右[一二三四五六七八九十]+首|案|編|題', tail)
                if m and 0 < m.start() <= 3:  # 正文末幾字全宋詞無，仍屬正文
                    body, tail = body + tail[:m.start()], tail[m.start():]
                lost = rebase.lost
                ins, filled_by_stanza = stanza_punct(body, ins)
                if filled_by_stanza:
                    w['punct_by_stanza'] = '下闋與全宋詞整段不同（全宋詞所收為他本異文），朱本下闋標點按本詞上闋句式補定'
                    lost = 0
                else:
                    w.pop('punct_by_stanza', None)
                if lost and bp:  # 全宋詞標點有移不進的（多因用字不同），以補遺本的標點補在全宋詞未覆蓋的字後
                    ins_b, _, _ = rebase(flat, bp[1])
                    filled = 0
                    for i, v in ins_b.items():
                        if i not in ins and i <= last:
                            ins[i] = v.replace('\n', ''); filled += 1
                    lost = max(0, lost - filled)
                w['punct_note'] = f'朱本與全宋詞用字不同處，約有 {lost} 個標點未能移入，待補' if lost else None
                endp = re.search(r'[。？！]\s*$', qsc)
                if endp and (len(body) - 1) not in ins:  # 篇末標點
                    ins[len(body) - 1] = endp.group(0).strip()
                    lost = max(0, lost - 1)
                    w['punct_note'] = f'朱本與全宋詞用字不同處，約有 {lost} 個標點未能移入，待補' if lost else None
                out = []
                for i, c in enumerate(body):
                    out.append(c)
                    if i in ins:
                        out.append(ins[i])
                lines = [l for l in ''.join(out).split('\n') if l.strip()]
                w['text'] = lines
                w['zhu_jiao'] = tail or None
                w['source_main'] = {'name': ZHU + w['zhu']['vol'], 'note': '彊村叢書本，Project Gutenberg #24028',
                                    'url': 'https://www.gutenberg.org/ebooks/24028'}
                w['glyph_note'] = '正文照錄朱本字形（多舊字形，如淸、靑）；標點、分行據全宋詞對齊移入'
                base_name, base = ZHU, body
                stats['朱本'] += 1
        if not base_name and bp:
            page, body = bp
            # 取補遺頁中與全宋詞對上的範圍（去掉小序、題記），連其標點
            sc = chars(body)
            Q = [nchar(c) for _, c in chars(qsc)]
            sm = difflib.SequenceMatcher(None, [nchar(c) for _, c in sc], Q, autojunk=False)
            eq = [op for op in sm.get_opcodes() if op[0] == 'equal']
            if eq:
                s0, s1 = sc[eq[0][1]][0], sc[eq[-1][2] - 1][0] + 1
                seg = body[s0:s1]
                while s1 < len(body) and body[s1] in PUN:
                    seg += body[s1]; s1 += 1
                lines = [x for x in re.findall(r'[^。？！\n]+[。？！]?', seg) if x.strip()]
                w['text'] = lines
                w['source_main'] = {'name': BUYI + '〈' + page + '〉', 'url': 'https://zh.wikisource.org/wiki/' + page}
                w['glyph_note'] = '朱本未收；正文、標點照錄維基文庫《東坡全集》補遺'
                base_name, base = BUYI, [c for _, c in chars(seg)]
                stats['補遺'] += 1
        if not base_name:
            w['text'] = w['text_qsc']
            w['source_main'] = {'name': QSC, 'url': None}
            w['glyph_note'] = '朱本、補遺皆未收；以全宋詞為底本（chinese-poetry 簡體轉繁）'
            base_name, base = QSC, [c for _, c in chars(qsc)]
            stats['全宋詞'] += 1
        wit = [(QSC, qsc), (WER, wer), (BUYI, bp[1] if bp else None)]
        wit = [x for x in wit if x[0] != base_name]
        if w.get('punct_by_stanza'):  # 下闋他本整段不同：上闋逐字出校，下闋整段出一條
            S = len(base) // 2
            w['jiaoji'] = notes_against(list(base[:S]), wit)
            qc = chars(qsc)
            alt = ''.join(c for _, c in qc[S:])
            alt_p = qsc[qc[S][0]:].replace('\n', '') if len(qc) > S else alt  # 帶全宋詞標點
            srcs = [nm for nm, t in wit if t and alt[:4] in ''.join(c for _, c in chars(t))]
            if srcs:
                w['jiaoji'].append({'siku': ''.join(base[S:]), 'other': alt_p, 'sources': srcs, 'context': '下闋', 'whole': True})
        else:
            w['jiaoji'] = notes_against(list(base), wit)
        w['variants_qsc'] = w.get('variants')  # 舊的兩本對校記錄（全宋詞 vs Werneror），保留備查
        w['variants'] = []
        w['variants_status'] = '以朱本為準，他本異文列為校記（主人 2026-12-13 決定）'
        w.pop('buyi_jiao', None)
    stats['標點有缺'] = sum(1 for w in ci if w.get('punct_note'))
    json.dump(ci, open(p, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    from collections import Counter
    c = Counter(s for w in ci for j in (w.get('jiaoji') or []) for s in j['sources'])
    n = sum(len(w.get('jiaoji') or []) for w in ci)
    print('底本', stats, '；校記', n, '條，涉及', sum(1 for w in ci if w.get('jiaoji')), '首；各本', dict(c))


if __name__ == '__main__':
    main()
