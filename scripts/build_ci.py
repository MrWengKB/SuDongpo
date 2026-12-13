#!/usr/bin/env python3
"""導入東坡詞：chinese-poetry（底本）+ Werneror/Poetry（第二來源）。

原則：原文只來自數據源，腳本不補字、不改字。
- text_original：底本原始字形（簡體），一字不改
- text：用 OpenCC s2t 機械轉換為繁體（轉換結果待人工校對，見 glyph_note）
- variants：與第二來源逐字比對得出的異文，只記錄，不取捨

用法：先執行 scripts/fetch_sources.sh，再執行 python3 scripts/build_ci.py
"""
import csv
import difflib
import glob
import json
import os
import re

import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw')
S2T = opencc.OpenCC('s2tw')  # 臺灣通行字形（為、裡、峰），不轉換詞彙

PUNCT = re.compile(r'[，。、；：？！“”‘’「」『』（）《》〈〉·・—…\s,.;:?!()\[\]【】]')
GANZHI_STEMS = '甲乙丙丁戊己庚辛壬癸'
GANZHI_BRANCHES = '子丑寅卯辰巳午未申酉戌亥'
ERAS = [  # (起始公元年, 年號)，改元之年按新年號計
    (1034, '景祐'), (1038, '宝元'), (1040, '康定'), (1041, '庆历'), (1049, '皇祐'),
    (1054, '至和'), (1056, '嘉祐'), (1064, '治平'), (1068, '熙宁'), (1078, '元丰'),
    (1086, '元祐'), (1094, '绍圣'), (1098, '元符'), (1101, '建中靖国'),
]
CN_NUM = {'元': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7,
          '八': 8, '九': 9, '十': 10}


# 簡繁一對多、古文中 OpenCC 易誤轉的字。只依上下文規則決定字形，不改動底本用字。
YU_COMPOUND = set('年生音香韵韻寒醉春花霞波力味暇烬燼事闲閒杭晖暉粮糧地庆慶荫蔭党黨孽')
NUM = '一二三四五六七八九十百千万两数几'
AMBIGUOUS = '云余里发后干只台制复历卷系范斗谷丑冲汇获尽适征郁松叶采蒙须吁志致钟准折帘面'


# 個別詞組覆核結果（簡體詞組 → 繁體詞組），逐條人工確認後加入
PHRASES = {
    '有云驾': '有雲駕', '水云何处': '水雲何處', '齿发清歌': '齒發清歌',
    '与余同': '與余同', '为余': '為余',
    # 2026-12-13 與維基文庫《東坡全集》補遺繁體本比對後確認的轉換選字錯誤（見 reports/ci_buyi_compare.csv）
    '谁云会': '誰云會', '海里猴': '海裡猴', '君独只': '君獨隻', '天外征鸿': '天外征鴻', '凭征鞍': '憑征鞍', '花须吐': '花鬚吐',
}


def fix_glyphs(src, out, is_preface):
    """src 為簡體原文，out 為 OpenCC 結果（逐字對應）。按規則校正特定字。"""
    if len(src) != len(out):
        return out
    o = list(out)
    for i, ch in enumerate(src):
        prev = src[i - 1] if i else ''
        nxt = src[i + 1] if i + 1 < len(src) else ''
        if ch == '云':
            # 「云」作「說」解：云：、云云、云尔、句末「云。」，或前接 曰/赋/诗/词/歌/或/人/所
            if (nxt and nxt in '：:') or nxt == '云' or prev == '云' or nxt == '尔' or \
               (is_preface and not nxt and prev not in '朝白青暮行彩祥紫') or \
               (is_preface and ((nxt and nxt in '。，') or (prev and prev in '曰赋诗词歌或人所有尝亦客序'))):
                o[i] = '云'
        elif ch == '余':
                        # 小序中除「餘年／其餘／百餘」等複詞外，作第一人稱「余」
            if is_preface and (i == 0 or (nxt not in YU_COMPOUND and prev not in '有其残殘百千十之无無剩盈' + NUM)):
                o[i] = '余'
        elif ch == '里' and prev and prev in NUM:
            o[i] = '里'
    for k, v in PHRASES.items():
        for m in re.finditer(re.escape(k), src):
            o[m.start():m.end()] = list(v)
    return ''.join(o)


def t(s, is_preface=False):
    """機械繁體轉換（OpenCC s2t + 少量上下文規則），並把彎引號換成直角引號。"""
    if not s:
        return s
    out = fix_glyphs(s, S2T.convert(s), is_preface)
    return out.replace('“', '「').replace('”', '」').replace('‘', '『').replace('’', '』')


def glyph_flags(src):
    """列出含一對多字的位置，供人工覆核繁體字形。"""
    return [i for i, ch in enumerate(src) if ch in AMBIGUOUS]


def strip(s):
    return PUNCT.sub('', s)


def cn_to_int(s):
    if s in CN_NUM:
        return CN_NUM[s]
    if s.startswith('十'):
        return 10 + CN_NUM.get(s[1:], 0)
    if '十' in s:
        a, _, b = s.partition('十')
        return CN_NUM[a] * 10 + (CN_NUM[b] if b else 0)
    return None


def year_from_text(s):
    """從小序／題目中的年號紀年或干支推定公元年。只用於有明文的情形。"""
    if not s:
        return None, None
    for start, era in ERAS:
        m = re.search(era + r'([元一二三四五六七八九十]{1,3})年', s)
        if m:
            n = cn_to_int(m.group(1))
            if n:
                return start + n - 1, f'據題序「{t(m.group(0))}」推定'
    m = re.search('([' + GANZHI_STEMS + '])([' + GANZHI_BRANCHES + '])', s)
    if m:
        si, bi = GANZHI_STEMS.index(m.group(1)), GANZHI_BRANCHES.index(m.group(2))
        if si % 2 == bi % 2:
            cyc = next(k for k in range(60) if k % 10 == si and k % 12 == bi)
            # 1037–1101 之間；1037–1041 與 1097–1101 干支重複，幼年不可能作詞，取後者
            cands = [y for y in range(1037, 1102) if (y - 4) % 60 == cyc]
            y = max(cands)
            if y >= 1054:  # 十八歲以前不計，避免把非紀年用字誤認為干支
                return y, f'據題序干支「{t(m.group(0))}」推定，待審'
    return None, None


def apply_variants(paragraphs, ops):
    """把主人審定為「從校本」的異文寫入正文；標點與分行沿用底本。"""
    raw = '\n'.join(paragraphs)
    chars = list(raw)
    idx = [i for i, ch in enumerate(chars) if not PUNCT.match(ch)]
    for v in sorted(ops, key=lambda v: v['pos'], reverse=True):
        i1, n = v['pos'], len(v['base_s'])
        if n:
            pos = [idx[k] for k in range(i1, i1 + n)]
            for k in reversed(pos[1:]):
                del chars[k]
            chars[pos[0]] = v['other_s']
        else:  # insert
            at = idx[i1] if i1 < len(idx) else idx[-1] + 1
            chars.insert(at, v['other_s'])
    return ''.join(chars).split('\n')


def load_base():
    rows = []
    files = sorted(glob.glob(os.path.join(RAW, 'chinese-poetry', '宋词', 'ci.song.*.json')),
                   key=lambda p: int(re.search(r'ci\.song\.(\d+)', p).group(1)))
    for f in files:
        for i, d in enumerate(json.load(open(f, encoding='utf8'))):
            if d.get('author') == '苏轼':
                rows.append((os.path.basename(f), i, d))
    return rows


def load_second():
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, 'Werneror-Poetry', '宋_*.csv'))):
        with open(f, encoding='utf8') as fh:
            for i, r in enumerate(csv.DictReader(fh)):
                if r['作者'] == '苏轼':
                    rows.append((os.path.basename(f), i, r))
    return rows


def diff(a, b):
    out = []
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            continue
        ctx = a[max(0, i1 - 4):i1] + '〔' + a[i1:i2] + '〕' + a[i2:i2 + 4]
        out.append({'type': op, 'base': t(a[i1:i2]), 'other': t(b[j1:j2]),
                    'base_s': a[i1:i2], 'other_s': b[j1:j2], 'pos': i1,
                    'context': t(a[max(0, i1 - 4):i1]) + '〔' + t(a[i1:i2]) + '〕' + t(a[i2:i2 + 4]),
                    'context_s': ctx})
    return out


def main():
    decisions = json.load(open(os.path.join(ROOT, 'scripts', 'review_decisions.json'), encoding='utf8'))
    vdec, gdec = decisions['ci_variants'], decisions['ci_glyph_review']
    base = load_base()
    second = load_second()
    sec_index = [(strip(r['内容']), f, i, r) for f, i, r in second]
    by_prefix = {}
    for item in sec_index:
        by_prefix.setdefault(item[0][:6], []).append(item)

    works, variant_rows, used = [], [], set()
    for n, (fname, idx, d) in enumerate(base, 1):
        wid = f'ci-{n:04d}'
        paragraphs = d['paragraphs']
        raw_text = ''.join(paragraphs)
        key = strip(raw_text)
        cipai = d['rhythmic']

        # 找第二來源中最接近的一首
        cands = by_prefix.get(key[:6], []) or sec_index
        best, best_r = None, 0.0
        for item in cands:
            if item[1:3] in used:
                continue
            if abs(len(item[0]) - len(key)) > max(10, len(key) * 0.3):
                continue
            r = difflib.SequenceMatcher(None, key, item[0], autojunk=False).ratio()
            if r > best_r:
                best, best_r = item, r
        match = best if best and best_r >= 0.6 else None

        preface_raw, second_src, var = None, None, None
        if match:
            used.add(match[1:3])
            title2 = match[3]['题目'].strip()
            rest = title2[len(cipai):].strip() if title2.startswith(cipai) else title2
            parts = re.split(r'[ 　]', title2, maxsplit=1)
            if not title2.startswith(cipai) and len(parts) == 2:
                rest = parts[1]
            preface_raw = rest or None
            second_src = {
                'dataset': 'Werneror/Poetry', 'file': match[1], 'row': match[2] + 2,
                'title': t(title2), 'similarity': round(best_r, 3),
            }
            var = diff(key, match[0])
            bname = decisions['source_names']['chinese-poetry']
            follow = f'此處從{decisions["source_names"]["Werneror/Poetry"]}'
            b2 = match[0]
            sm_ops = [op for op in difflib.SequenceMatcher(None, key, b2, autojunk=False).get_opcodes() if op[0] != 'equal']
            for v, (op, i1, i2, j1, j2) in zip(var, sm_ops):
                v['decision'] = vdec['default']
                if v['base'] == v['other']:
                    v['note'] = None  # 僅簡體字形不同，繁體一致，不出校記
                elif op == 'replace':
                    v['note'] = f'「{v["other"]}」，{bname}作「{v["base"]}」，{follow}。'
                else:  # 增刪：帶前後各二字
                    adopted_ctx = t(b2[max(0, j1 - 2):j2 + 2])
                    base_ctx = t(key[max(0, i1 - 2):i2 + 2])
                    v['note'] = f'「{adopted_ctx}」，{bname}作「{base_ctx}」，{follow}。'
                variant_rows.append({
                    'id': wid, 'cipai': t(cipai), 'type': v['type'],
                    'base': v['base_s'], 'other': v['other_s'],
                    'base_t': v['base'], 'other_t': v['other'],
                    'context': v['context'], 'decision': v['decision'],
                })

        text_note = None
        if var and any(v['type'] != 'replace' for v in var):
            # 有增刪、移位者，標點無法沿用底本，改用校本全文（含標點），按句末標點分行
            adopted = [x for x in re.split(r'(?<=[。？！])', match[3]['内容'].strip()) if x]
            text_note = '有增刪異文，正文用校本全文（含標點）'
        elif var:
            adopted = apply_variants(paragraphs, var)
            text_note = '異文從校本，標點、分行從底本'
        else:
            adopted = list(paragraphs)
        assert strip(''.join(adopted)) == (match[0] if match and var else key), wid
        first_line = re.split(r'[，。、；？！]', ''.join(adopted))[0]
        year, year_note = year_from_text(preface_raw)
        fragment = cipai == '失调名' or len(key) < 20 or '□' in raw_text

        works.append({
            'id': wid,
            'cipai': t(cipai),
            'first_line': t(first_line),
            'title': f'{t(cipai)}（{t(first_line)}）',
            'preface': t(preface_raw, True),
            '_preface_raw': preface_raw,
            'text': [t(p) for p in adopted],
            'text_adopted_s': adopted,
            'text_base': [t(p) for p in paragraphs] if var else None,
            'text_note': text_note,
            'text_original': paragraphs,
            'glyph_note': f'繁體由 OpenCC s2tw 自簡體機械轉換並經上下文規則校正；{gdec["by"]}{gdec["result"]}（{gdec["date"]}）',
            'glyph_review': sum(len(glyph_flags(x)) for x in paragraphs + ([preface_raw] if preface_raw else [])),
            'year': year,
            'year_note': year_note,
            'year_disputed': False,
            'place': None,
            'people': [],
            'fragment': fragment,
            'tags': d.get('tags', []),
            'source': {'dataset': 'chinese-poetry', 'path': f'宋词/{fname}', 'index': idx},
            'source2': second_src,
            'variants': var,
            'variants_status': (f'{vdec["by"]}審定：{vdec["default"]}（{vdec["date"]}）' if var
                                else ('無異文' if match else '第二來源未收')),
            'notes': None,
            'notes_status': None,
        })

    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    with open(os.path.join(ROOT, 'reports', 'ci_variants.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['id', 'cipai', 'type', 'base', 'other', 'base_t', 'other_t', 'context', 'decision'])
        w.writeheader()
        for r in variant_rows:
            w.writerow(r)

    with open(os.path.join(ROOT, 'reports', 'ci_glyph_review.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'field', 'char_simplified', 'char_traditional', 'context_simplified', 'context_traditional', 'ok'])
        for wk in works:
            srcs = [('preface', wk['_preface_raw'])] if wk['_preface_raw'] else []
            srcs += [('text', p) for p in wk['text_adopted_s']]
            for field, src in srcs:
                out = t(src, field == 'preface')
                for i in glyph_flags(src):
                    w.writerow([wk['id'], field, src[i], out[i] if len(out) == len(src) else '?',
                                src[max(0, i - 4):i + 5], out[max(0, i - 4):i + 5], gdec['result']])
    for wk in works:
        del wk['_preface_raw']
    with open(os.path.join(ROOT, 'data', 'ci.json'), 'w', encoding='utf8') as f:
        json.dump(works, f, ensure_ascii=False, indent=1)

    matched = sum(1 for w_ in works if w_['source2'])
    clean = sum(1 for w_ in works if w_['variants'] == [])
    print(f'詞 {len(works)} 首；第二來源匹配 {matched}；無異文 {clean}；異文 {len(variant_rows)} 條；'
          f'由題序推定年份 {sum(1 for w_ in works if w_["year"])} 首；殘篇 {sum(1 for w_ in works if w_["fragment"])}')


if __name__ == '__main__':
    main()
