#!/usr/bin/env python3
"""生成 data/yixiang.json 與 data/yixiang/<意象>.json：意象索引。

方法（主人 2026-12-14 定）：
- 語料：本站詩、詞全部正文；賦（文中「賦」類）只列用例，不計入選取。篇題、小序、自注不計。
- 基線：chinese-poetry「全唐诗」目錄下宋詩（即《全宋詩》，除去蘇軾），詞以「宋词」（《全宋詞》，除去蘇軾）。
  比較用 chinese-poetry 中的蘇軾詩詞，與基線同一來源、同一字形系統。
- 異體合併：OpenCC 的日、臺、港異體表，加上四庫本與《全宋詩》逐字對齊得出的字形對照，合併為同一字計數。
- 候選只收名物（天象、山水、草木、禽獸、器物飲食、居所、身體）與地名人名；這一步是編者判斷，全部候選及數字見 reports/意象候選統計.csv。
- 入選：甲、常見：詩詞合計 ≥150 次。乙、特色：≥30 次，且對《全宋詩》或《全宋詞》對數似然比 G² ≥ 15.13（p<0.0001）而偏多。
  丙、專名：≥20 次，G² ≥ 10.83（p<0.001）。丁、編者所選。
- 甲組剔除「玉、金、門、書、城、田、衣」（多作修飾語或泛稱）；時令與時間詞「天、日、春、秋、夜」不收（主人 2026-12-14 定）。
- 不做年份分布：已繫年的詩只約一成半（主人 2026-12-14 定）。

用法：python3 scripts/build_yixiang.py   （需 raw/chinese-poetry，即 chinese-poetry 倉庫的「全唐诗」「宋词」兩目錄）
"""
import collections
import csv
import glob
import json
import math
import os
import re

import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CP = os.path.join(ROOT, 'raw', 'chinese-poetry')
DATA = os.path.join(ROOT, 'data')
HAN = re.compile(r'[㐀-鿿\U00020000-\U0002ffff]')

# ---------- 候選（名物與專名，編者所標） ----------
CANDIDATES = {
    '天象': '月 風 雲 雨 雪 霜 露 星 雷 煙 冰 虹 霧 火',
    '山水': '山 水 江 湖 海 溪 泉 河 石 沙 泥 嶺 谷 峯 巖 波 浪 川 井 池 潮 洲 灘',
    '草木': '花 竹 松 柳 梅 菊 荷 蓮 桃 草 葉 蘭 桂 柏 茶 荔支 橘 梨 棗 麥 桑 筍 蓬 茅 苔 楊花 海棠 杏 芭蕉 蘆 萍 藤 芝 稻 禾 李 榴 喬木 黃精 薝蔔 楊梅 黃茅 蔬 藥',
    '禽獸': '鴻 雁 鶴 魚 龍 馬 牛 鳥 雞 燕 鷗 鷺 鴉 鶯 蛇 虎 鹿 猿 蟬 蝶 鵝 鴨 鳳 蛟 鵲 鷹 麋鹿 蜂 蟹 螢 羊 犬 驥 豬',
    '器物飲食': '舟 船 扁舟 酒 樽 杯 琴 燈 枕 杖 蓑 笠 鼓 劍 鏡 筆 硯 墨 扇 牀 帆 簾 笛 鐘 棋 瓶 鼎 車 書 羹 餅 粥 肉 蜜 裙 薪 乳 盆 銅 犀 甕 盞 米 瓦 繭 衫 鐵 玉 金 珠 錢 衣 冠 帽 屐 芒鞋 竹杖',
    '居所': '堂 亭 樓 門 窗 庭 園 寺 橋 城 田 屋',
    '身體': '髮 白髮 鬚 髯 眉 骨 頰 腹 腰 耳',
    '時令': '天 日 春 秋 夜',
    '專名': '東坡 雪堂 赤壁 西湖 黃州 羅浮 峨眉 仇池 海南 臨皋 惠州 儋耳 彭城 錢塘 廬山 淵明 子由',
}
EXCLUDE_A = {'玉': '多作修飾語（玉堂、玉樓、玉人等）', '金': '多作修飾語或泛稱（金石、黃金等）', '門': '泛稱', '書': '多指書信、書籍、書法，泛稱',
             '城': '泛稱', '田': '泛稱', '衣': '泛稱'}
TIME = set('天日春秋夜')
EDITOR = {'菊': '主人所選', '鴻': '主人所選'}
MERGE = {'白髮': '髮'}  # 併入某頁，不另立

# 義項排除：命中這些正則的，不算該意象（頁面列出排除了哪些）
SENSE = {
    '月': (r'[一二三四五六七八九十正臘臈閏數累經每是今前後]月(?![明光色華影輪下中上])|歲月|月[一二三四五六七八九十]日|月日|月令|日月', '表時間（正月、五月、歲月、日月等）'),
    '風': (r'風[俗流雅騷化節教采土味氣度]|[國雅家古文民遺高]風', '指風俗、風氣、風度、文風等'),
    '水': (r'水[部曹衡]', '官名'),
    '石': (r'[一二三四五六七八九十百千萬斛儋]石', '量詞（斗石之石）'),
    '花': (r'眼花', '眼花'),
    '馬': (r'司馬', '官名「司馬」'),
    '龍': (r'龍圖', '「龍圖閣」等官名'),
    '草': (r'草[書草聖玄]|起草', '草書、草草、起草等'),
    '雪': (r'[昭湔洗]雪|雪[恥]', '昭雪、雪恥等'),
    '牛': (r'[斗]牛', '星宿「斗牛」'),
}


def build_varmap():
    dd = os.path.join(os.path.dirname(opencc.__file__), 'dictionary')
    vm = {}
    bl = set('煙連芸予余弁欠御參才台岳')

    def load(fn, rev):
        for line in open(os.path.join(dd, fn), encoding='utf-8'):
            a, b = line.rstrip('\n').split('\t')
            bs = b.split(' ')
            pairs = [(v, a) for v in bs] if rev else [(a, bs[0])]
            for v, s in pairs:
                if len(v) == 1 and len(s) == 1 and v != s and v not in bl:
                    vm.setdefault(v, s)
    load('JPVariants.txt', True)
    load('TWVariantsRev.txt', False)
    load('HKVariantsRev.txt', False)
    # 四庫本與《全宋詩》逐字對齊：某字在全宋詩本幾乎不用、且穩定對應另一字者，視為異體
    shi = json.load(open(os.path.join(DATA, 'shi.json'), encoding='utf-8'))
    pairs = collections.Counter()
    qn = collections.Counter()
    sn = collections.Counter()
    for w in shi:
        q = w.get('text_qss') or []
        qn.update(''.join(q))
        sn.update(''.join(w['text']))
        if len(q) != len(w['text']):
            continue
        for a, b in zip(w['text'], q):
            if len(a) == len(b):
                for x, y in zip(a, b):
                    if x != y and HAN.match(x):
                        pairs[(x, y)] += 1
    byx = collections.defaultdict(collections.Counter)
    for (x, y), n in pairs.items():
        byx[x][y] += n
    for x, c in byx.items():
        y, n = c.most_common(1)[0]
        if x not in vm and n >= 3 and qn[x] <= 0.05 * sn[x] and n >= 0.6 * sum(c.values()):
            vm[x] = y
    for a, b in [('掛', '挂'), ('鬭', '鬥'), ('鬬', '鬥'), ('凄', '淒'), ('床', '牀'), ('欹', '敧'), ('烟', '煙'), ('鶑', '鶯'), ('鸎', '鶯'), ('枝', '枝')]:
        vm[a] = b
    # 合併成等價類，取 OpenCC 標準繁體字為代表
    par = {}

    def f(x):
        while par.get(x, x) != x:
            x = par[x]
        return x
    for a, b in vm.items():
        ra, rb = f(a), f(b)
        if ra != rb:
            par[ra] = rb
    ts = set(l.split('\t')[0] for l in open(os.path.join(dd, 'TSCharacters.txt'), encoding='utf-8'))
    cls = collections.defaultdict(set)
    for c in set(vm) | set(vm.values()):
        cls[f(c)].add(c)
    out = {}
    for cs in cls.values():
        canon = max(cs, key=lambda c: (c in ts or c not in vm, sn.get(c, 0) + qn.get(c, 0), c))
        for c in cs:
            if c != canon:
                out[c] = canon
    return out


VM = build_varmap()


def N(t):
    return ''.join(VM.get(c, c) for c in t)


def hits_in(line, term):
    """回傳 (有效命中位置, 排除命中位置)；line 已正規化。位置以字（code point）計。"""
    pos = [m.start() for m in re.finditer(re.escape(term), line)]
    if term not in SENSE or not pos:
        return pos, []
    bad = set()
    for m in re.finditer(SENSE[term][0], line):
        for p in pos:
            if m.start() <= p < m.end():
                bad.add(p)
    return [p for p in pos if p not in bad], sorted(bad)


def g2(a, b, n1, n2):
    if a == 0:
        return 0.0, 0.0
    e1 = n1 * (a + b) / (n1 + n2)
    e2 = n2 * (a + b) / (n1 + n2)
    g = 2 * (a * math.log(a / e1) + (b * math.log(b / e2) if b else 0))
    lr = math.log2((a / n1) / ((b + 0.5) / n2))
    return (g if lr > 0 else -g), lr


NOTE = re.compile(r'（一作[^）]*）')


def lines_of(w, key):
    """作品正文各行；標點本中夾注的「（一作某）」校語不算正文，去掉。"""
    return [NOTE.sub('', l) for l in (w.get(key) or w['text'])]


def han_len(s):
    return len(HAN.findall(s))


BASELINE = os.path.join(ROOT, 'scripts', 'yixiang_baseline.json')


def baseline_stats():
    """《全宋詩》《全宋詞》基線數字。有 raw/chinese-poetry 時重新計算並存入 scripts/yixiang_baseline.json；
    沒有時（如 GitHub Actions）直接讀該檔。本站正文改動不影響基線。"""
    if not os.path.isdir(os.path.join(CP, '全唐诗')):
        return json.load(open(BASELINE, encoding='utf-8'))
    t2s = opencc.OpenCC('t2s')
    qs, qo, cs, co = [], [], [], []
    for f in glob.glob(os.path.join(CP, '全唐诗', 'poet.song.*.json')):
        for p in json.load(open(f, encoding='utf-8')):
            (qs if p['author'] in ('蘇軾', '苏轼') else qo).extend(N(l) for l in p['paragraphs'])
    for f in glob.glob(os.path.join(CP, '宋词', 'ci.song.*.json')):
        for p in json.load(open(f, encoding='utf-8')):
            (cs if p['author'] == '苏轼' else co).extend(p['paragraphs'])
    n1, n2 = sum(map(han_len, qs)), sum(map(han_len, qo))
    m1, m2 = sum(map(han_len, cs)), sum(map(han_len, co))
    cs_t, co_t = '\n'.join(cs), '\n'.join(co)
    qs_t, qo_t = '\n'.join(qs), '\n'.join(qo)
    terms = {}
    for ts in CANDIDATES.values():
        for term in ts.split():
            t = N(term)
            a = len(hits_in(qs_t, t)[0])
            b = len(hits_in(qo_t, t)[0])
            g, lr = g2(a, b, n1, n2)
            ts_ = t2s.convert(term)
            ac, bc = cs_t.count(ts_), co_t.count(ts_)
            gc, lrc = g2(ac, bc, m1, m2)
            terms[term] = dict(qss=[a, round(a / n1 * 1e4, 2), round(b / n2 * 1e4, 2)], g2=round(g, 1), lr=round(lr, 2),
                               qsc=[ac, round(ac / m1 * 1e4, 2), round(bc / m2 * 1e4, 2)], ci_g2=round(gc, 1), ci_lr=round(lrc, 2))
    out = dict(chars=dict(qss_su=n1, qss_other=n2, qsc_su=m1, qsc_other=m2), terms=terms)
    json.dump(out, open(BASELINE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return out


def main():
    bl = baseline_stats()
    n1, n2, m1, m2 = bl['chars']['qss_su'], bl['chars']['qss_other'], bl['chars']['qsc_su'], bl['chars']['qsc_other']

    shi = json.load(open(os.path.join(DATA, 'shi.json'), encoding='utf-8'))
    ci = json.load(open(os.path.join(DATA, 'ci.json'), encoding='utf-8'))
    wen = json.load(open(os.path.join(DATA, 'wen.json'), encoding='utf-8'))
    fu = [w for w in wen if w['category'] == '賦']
    corpora = [('ci', ci, 'text'), ('shi', shi, 'text'), ('fu', fu, 'text_punct')]

    stats = {}
    for cat, terms in CANDIDATES.items():
        for term in terms.split():
            t = N(term)
            bt = bl['terms'][term]
            site = {}
            for kind, works, key in corpora:
                n = 0
                wk = 0
                for w in works:
                    h = sum(len(hits_in(N(l), t)[0]) for l in lines_of(w, key))
                    n += h
                    wk += 1 if h else 0
                site[kind] = [n, wk]
            stats[term] = dict(term=term, cat=cat, site=site, total=site['shi'][0] + site['ci'][0], **bt)

    def key(s, thr):
        return (s['g2'] >= thr and s['lr'] > 0) or (s['ci_g2'] >= thr and s['ci_lr'] > 0)
    for s in stats.values():
        s['distinct'] = key(s, 15.13)
        if s['cat'] == '專名':
            s['group'] = '丙' if s['total'] >= 20 and key(s, 10.83) else None
        elif s['term'] in TIME:
            s['group'] = None
        elif s['total'] >= 150:
            s['group'] = '甲'
        elif s['total'] >= 30 and s['distinct']:
            s['group'] = '乙'
        elif s['term'] in EDITOR:
            s['group'] = '丁'
        else:
            s['group'] = None
        if s['term'] in EXCLUDE_A and s['group'] == '甲':
            s['group'] = None
            s['excluded'] = EXCLUDE_A[s['term']]
        if s['term'] in MERGE:
            s['merged_into'] = MERGE[s['term']]
            s['group'] = None

    # 用例
    os.makedirs(os.path.join(DATA, 'yixiang'), exist_ok=True)
    for f in glob.glob(os.path.join(DATA, 'yixiang', '*.json')):
        os.remove(f)
    chosen = [s for s in stats.values() if s['group']]
    for s in chosen:
        t = N(s['term'])
        out = {'ci': [], 'shi': [], 'fu': []}
        excl = []
        for kind, works, key_ in corpora:
            for w in works:
                for li, line in enumerate(lines_of(w, key_)):
                    nl = N(line)
                    good, bad = hits_in(nl, t)
                    if kind == 'fu' and (good or bad):
                        # 賦一段很長，只取含該字的句子
                        for m in re.finditer(r'[^。！？；]*[。！？；]?', line):
                            seg = m.group(0)
                            if not seg:
                                continue
                            gs, bs = hits_in(N(seg), t)
                            if gs:
                                out[kind].append([w['id'], w['title'], seg, gs, w.get('year')])
                            if bs:
                                excl.append([kind, w['id'], w['title'], seg, bs])
                        continue
                    if good:
                        out[kind].append([w['id'], w['title'], line, good, w.get('year')])
                    if bad:
                        excl.append([kind, w['id'], w['title'], line, bad])
        res = {'term': s['term'], 'hits': out, 'excluded': excl, 'sense_rule': SENSE.get(s['term'], [None, None])[1], 'sub': [k for k, v in MERGE.items() if v == s['term']]}
        json.dump(res, open(os.path.join(DATA, 'yixiang', s['term'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        s['n_excluded'] = len(excl)

    index = {
        'generated': '2026-12-14',
        'corpus': {'shi': len(shi), 'ci': len(ci), 'fu': len(fu)},
        'baseline': {'qss_su_chars': n1, 'qss_other_chars': n2, 'qss_other_poems': None, 'qsc_su_chars': m1, 'qsc_other_chars': m2},
        'variant_pairs': len(VM),
        'excluded_A': EXCLUDE_A,
        'time_words': sorted(TIME),
        'merged': MERGE,
        'items': sorted(chosen, key=lambda s: ('甲乙丙丁'.index(s['group']), -s['total'])),
    }
    json.dump(index, open(os.path.join(DATA, 'yixiang.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(ROOT, 'reports', '意象候選統計.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['類', '詞', '組', '詩次數', '詩篇數', '詞次數', '詞篇數', '賦次數', '全宋詩本_蘇軾每萬字', '全宋詩_他人每萬字', '詩_log2比', '詩_G2', '全宋詞本_蘇軾每萬字', '全宋詞_他人每萬字', '詞_log2比', '詞_G2', '說明'])
        for s in sorted(stats.values(), key=lambda s: -s['total']):
            note = s.get('excluded') or ('併入「%s」' % s['merged_into'] if s.get('merged_into') else ('時令、時間詞，不收' if s['term'] in TIME else ''))
            w.writerow([s['cat'], s['term'], s['group'] or '', s['site']['shi'][0], s['site']['shi'][1], s['site']['ci'][0], s['site']['ci'][1], s['site']['fu'][0],
                        s['qss'][1], s['qss'][2], s['lr'], s['g2'], s['qsc'][1], s['qsc'][2], s['ci_lr'], s['ci_g2'], note])
    print(len(chosen), 'items;', ' '.join(s['term'] + s['group'] for s in index['items']))


if __name__ == '__main__':
    main()
