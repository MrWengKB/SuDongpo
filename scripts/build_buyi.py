#!/usr/bin/env python3
"""併入維基文庫〈東坡全集〉目錄卷一百十五之後的「補遺」（四庫本以外所收），不另立一集，按詩、詞、文分入各集。

- 原文、標點照錄維基文庫各頁（raw/dpqj_p/v115_0108 以後，由 fetch_dump_pages.py 取得），不改字、不補字。
- 去重：與本站已有詩、詞、文逐一比對（去標點、轉簡、統一異體後的三字組）。詩、詞：此頁五成以上見於本站，或本站某首七成以上見於此頁（此頁多小序時），視為重出；文：與本站某篇重合五成以上視為重出。重出者不再併入。
- 目錄連到消歧義頁（同名詞牌多人之作）者，無法確定是哪一首，不收，列入報告。
- 分類：補遺目錄依次為詩（第 108–256 條）、詞（257–601）、文（602 以後）；文體按篇題推定。
- 繫年（每條注明依據）：
  1. 題中、篇首或篇末有年號紀年（如「元祐二年」）或干支紀年（如「甲辰十二月」）；
  2. 前後篇推算：補遺詩、詞兩部分大體按年編次時，取前後最近已知年份（已繫年者及與本站重出而已繫年者）；前後同年即繫該年，不同年則繫前一年份並注明範圍；
  3. 地名推定：題中，或正文中言及身在（「在、居、至、今、謫」等字後，且非「昔、嘗、官、自、過」等追述）年表中僅居留一段時期的一個地方，按居留年份範圍，暫繫首年。
  無以上依據者待繫年。
執行順序：build_punct_wen.py 之後（已有各集正文定稿後）。
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_dpqj_punct import index
from build_punct_wen import clean_wiki, norm_chars

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, CI_START, WEN_START = 108, 257, 602
DUP_UNION = 0.5   # 詩、詞：三字組有五成以上見於本站已有作品，視為重出
DUP_BEST = 0.5    # 文：單篇三字組重合五成以上，視為重出
# 人工核定的重出（三字組比對漏判者）
MANUAL_DUP = {401: 'ci-0038'}  # 〈西江月（題蘄水溪橋柱）〉題序混入正文，即照野瀰瀰淺浪；主人 2026-12-14 核定
WS = 'https://zh.wikisource.org/wiki/'
SRC_NAME = '維基文庫《東坡全集》補遺'

ERAS = [('景祐', 1034), ('寶元', 1038), ('康定', 1040), ('慶曆', 1041), ('皇祐', 1049), ('至和', 1054), ('嘉祐', 1056), ('治平', 1064),
        ('熙寧', 1068), ('元豐', 1078), ('元祐', 1086), ('紹聖', 1094), ('元符', 1098), ('建中靖國', 1101)]
ERA_LEN = {'景祐': 4, '寶元': 2, '康定': 1, '慶曆': 8, '皇祐': 5, '至和': 2, '嘉祐': 8, '治平': 4, '熙寧': 10, '元豐': 8, '元祐': 8,
           '紹聖': 4, '元符': 3, '建中靖國': 1}
NUM = {'元': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
GAN, ZHI = '甲乙丙丁戊己庚辛壬癸', '子丑寅卯辰巳午未申酉戌亥'

# 只在一段時期居留的地方（據本站年表 data/places.json），及篇中可能的稱法
PLACE_ALIAS = {'fengxiang': ['鳳翔', '岐下', '岐陽'], 'mizhou': ['密州', '膠西', '超然臺'], 'xuzhou': ['徐州', '彭城', '黃樓'],
               'huzhou': ['湖州', '吳興', '霅溪'], 'huangzhou': ['黃州', '齊安', '雪堂', '臨皋'],
               'dengzhou': ['登州'], 'yingzhou': ['潁州', '汝陰'], 'dingzhou': ['定州', '中山'],
               'huizhou': ['惠州', '羅浮', '白鶴峰'], 'danzhou': ['儋州', '儋耳', '昌化']}


PAST = re.compile(r'(昔|舊|嘗|頃|曩|往|向|曾|官|自|過|憶|記)[^，。；]{0,3}$')
HERE = re.compile(r'(在|居|至|到|來|今|此|謫|守|知|寓|留)[^，。；]{0,3}$')


def place_here(word, title, body):
    """題中出現即算；正文中須像「在黃州」「今至惠州」這樣言及身在其地，前面有「昔、嘗、官、自、過」等追述字樣的不算。"""
    if word in title:
        return True
    for m in re.finditer(re.escape(word), body):
        before = body[max(0, m.start() - 4):m.start()]
        if HERE.search(before) and not PAST.search(before):
            return True
    return False


def cn_num(s):
    if s in NUM:
        return NUM[s]
    if s.startswith('十'):
        return 10 + NUM.get(s[1:], 0)
    if '十' in s:
        a, b = s.split('十')
        return NUM[a] * 10 + (NUM[b] if b else 0)
    return None


def era_years(s):
    out = []
    for m in re.finditer(r'(' + '|'.join(e for e, _ in ERAS) + r')([元一二三四五六七八九十]{1,3})年', s):
        n = cn_num(m.group(2))
        if n and n <= ERA_LEN[m.group(1)]:
            out.append((dict(ERAS)[m.group(1)] + n - 1, m.group(0), m.start()))
    return out


def gz_years(s):
    out = []
    for m in re.finditer(r'([' + GAN + '])([' + ZHI + r'])(?=歲|年|[正一二三四五六七八九十臘]{1,2}月|除日|元日|人日|重九)', s):
        g, z = GAN.index(m.group(1)), ZHI.index(m.group(2))
        if g % 2 != z % 2:
            continue
        k = next(k for k in range(60) if k % 10 == g and k % 12 == z)
        y = 1984 + k
        while y > 1101:
            y -= 60
        if y >= 1045:  # 十歲以前不取
            out.append((y, m.group(0), m.start()))
    return out


def explicit_year(title, text):
    """題中，或正文開頭、結尾 40 字內的紀年。"""
    for y, s, _ in era_years(title) + gz_years(title):
        return y, '題中', s
    flat = text.replace('\n', '')
    for where, part in (('篇首', flat[:40]), ('篇末', flat[-40:])):
        hits = era_years(part) + gz_years(part)
        if hits:
            y, s, _ = hits[0] if where == '篇首' else hits[-1]
            return y, where, s
    return None


def wen_category(t):
    rules = [(r'^(與|答|上|謝.*書|寄)', '尺牘'), (r'(跋|書.*後|^書|^題|^記|^評|^試)', '題跋'), (r'記$|記（', '記'),
             (r'(賀|謝|乞).*(表|狀)|表$|狀$|劄子', '表狀'), (r'祭.*文', '祭文'), (r'賦', '賦'), (r'傳', '傳'),
             (r'(銘|贊|頌|偈)', '贊銘頌'), (r'論|策', '論'), (r'(批答|制|詔|敕)', '制誥'), (r'啟', '啓'), (r'(敘|序|引)$', '序'),
             (r'墓誌|行狀', '墓誌行狀'), (r'(青詞|疏|祝|禱)', '祝文')]
    for pat, cat in rules:
        if re.search(pat, t):
            return cat
    return '雜著'


def plain(s):
    return ''.join(c for _, c in norm_chars(s))


def grams(s, n=3):
    return {s[k:k + n] for k in range(len(s) - n + 1)}


def clean_title(t):
    return re.sub(r'\s*\(\s*', '（', re.sub(r'\s*\)', '）', t)).replace('_', ' ').strip()


def clean_body(raw):
    raw = re.sub(r'-\{([^{}]*)\}-', r'\1', raw)
    notes = [clean_wiki(x).strip() for x in re.findall(r'\{\{\*\|((?:[^{}]|\{\{[^{}]*\}\})*)\}\}', raw)]
    body = clean_wiki(raw).strip()
    body = re.sub(r'\n{2,}', '\n', body)
    return body, [n for n in notes if n]


def lines_verse(body):
    out = []
    for para in body.split('\n'):
        out += [x for x in re.findall(r'[^。？！]+[。？！]?', para.strip()) if x.strip()]
    return out


def lnds_keep(seq):
    """seq: [(位置, 年)]，回傳最長非遞減子序列的位置集合（用以剔除與編次不合的錨點）。"""
    import bisect
    tails, idx, prev = [], [], [None] * len(seq)
    for k, (_, y) in enumerate(seq):
        j = bisect.bisect_right([seq[i][1] for i in idx], y)
        if j == len(idx):
            idx.append(k)
        else:
            idx[j] = k
        prev[k] = idx[j - 1] if j else None
    keep, k = set(), idx[-1] if idx else None
    while k is not None:
        keep.add(seq[k][0]); k = prev[k]
    return keep


def main():
    data = {k: json.load(open(os.path.join(ROOT, 'data', k + '.json'), encoding='utf8')) for k in ('shi', 'ci', 'wen')}
    for k in data:  # 重跑時先移除舊的補遺條目
        data[k] = [w for w in data[k] if not w.get('buyi')]
    ex, ytab = {}, {}
    for k, ws in data.items():
        for w in ws:
            ex[w['id']] = plain('\n'.join(w.get('text') or []))
            ytab[w['id']] = w.get('year')
    gi = {}
    for i, t in ex.items():
        for g in grams(t):
            gi.setdefault(g, set()).add(i)
    places = {p['id']: p for p in json.load(open(os.path.join(ROOT, 'data', 'places.json'), encoding='utf8'))}

    items, report = [], []
    for v, n, t in index():
        if v != 115 or n < START:
            continue
        sec = 'shi' if n < CI_START else 'ci' if n < WEN_START else 'wen'
        f = os.path.join(ROOT, 'raw', 'dpqj_p', f'v115_{n:04d}.txt')
        if not os.path.exists(f):
            report.append({'n': n, 'title': t, 'kind': sec, 'status': '頁面未取得'}); continue
        raw = open(f, encoding='utf8').read()
        if re.search(r'\{\{\s*(disambig|消歧義|versions)', raw, re.I):
            report.append({'n': n, 'title': t, 'kind': sec, 'status': '目錄連到消歧義頁，未能確定是哪一首，未收'}); continue
        page = raw.split('\n', 1)[0].replace('#TITLE ', '')
        body, notes = clean_body(raw.split('\n', 1)[1])
        G = grams(plain(body))
        if len(G) < 3:
            report.append({'n': n, 'title': t, 'kind': sec, 'status': '頁面無正文'}); continue
        cnt = {}
        for g in G:
            for i in gi.get(g, ()):
                cnt[i] = cnt.get(i, 0) + 1
        best = max(cnt.items(), key=lambda x: x[1]) if cnt else (None, 0)
        union = len(G & set(gi)) / len(G)
        # 詩、詞另查「本站某首幾乎全見於此頁」（此頁多出小序、題記時）
        contain = max((c / max(1, len(grams(ex[i]))) for i, c in cnt.items()), default=0)
        dup = (union >= DUP_UNION or contain >= 0.7) if sec != 'wen' else (best[1] / len(G) >= DUP_BEST)
        if n in MANUAL_DUP:
            dup, best = True, (MANUAL_DUP[n], best[1])
        it = {'n': n, 'title': clean_title(t), 'page': page, 'kind': sec, 'body': body, 'notes': notes,
              'dup_of': best[0] if dup else None, 'dup_year': ytab.get(best[0]) if dup else None}
        items.append(it)
        report.append({'n': n, 'title': t, 'kind': sec, 'status': '重出' if dup else '新增', 'match': best[0],
                       'overlap_best': round(best[1] / len(G), 2), 'overlap_union': round(union, 2)})

    # 繫年 1：紀年
    for it in items:
        it['year'] = None
        e = explicit_year(it['title'], it['body'])
        if e:
            it['year'], it['basis'], it['ynote'] = e[0], '紀年', f'{e[1]}有「{e[2]}」'
    # 繫年 2：前後篇推算（詩、詞各自）
    for sec in ('shi', 'ci'):
        seq = [it for it in items if it['kind'] == sec]
        anchors = [(k, it['year'] or it['dup_year']) for k, it in enumerate(seq) if (it['year'] or it['dup_year'])]
        keep = lnds_keep(anchors)
        good = [(k, y) for k, y in anchors if k in keep]
        print(sec, '錨點', len(anchors), '與編次相合', len(good))
        if len(good) < 0.7 * max(1, len(anchors)):
            print('  編次與年份不大相合，不作前後篇推算'); continue
        for k, it in enumerate(seq):
            if it['dup_of'] or it['year']:
                continue
            pv = [(j, y) for j, y in good if j < k]
            nx = [(j, y) for j, y in good if j > k]
            if not pv or not nx:
                continue
            (pj, py), (nj, ny) = pv[-1], nx[0]
            pt, nt = seq[pj]['title'], seq[nj]['title']
            if py == ny:
                it['year'], it['basis'], it['ynote'] = py, '前後篇推算', f'補遺編次在〈{pt}〉與〈{nt}〉之間，二篇皆在 {py} 年'
            elif ny - py <= 4:
                it['year'], it['basis'], it['range'] = py, '前後篇推算', [py, ny]
                it['ynote'] = f'補遺編次在〈{pt}〉（{py}）與〈{nt}〉（{ny}）之間，推為 {py}–{ny} 年間，暫繫 {py} 年'
    # 繫年 3：地名推定
    for it in items:
        if it['dup_of'] or it['year']:
            continue
        hit = {pid: [a for a in al if place_here(a, it['title'], it['body'])] for pid, al in PLACE_ALIAS.items()}
        hit = {k: v for k, v in hit.items() if v}
        if len(hit) != 1:
            continue
        pid, words = next(iter(hit.items()))
        ys = places[pid]['years']
        a, b = min(ys), max(ys)
        it['year'], it['basis'], it['range'] = a, '地名推定', [a, b] if b > a else None
        it['ynote'] = (f'篇中言及身在「{"、".join(words)}」，據年表居{places[pid]["song_name"]}在 {a}' + (f'–{b} 年，暫繫 {a} 年' if b > a else ' 年'))

    # 寫入
    add = {'shi': [], 'ci': [], 'wen': []}
    for it in items:
        if it['dup_of']:
            continue
        url = WS + it['page']
        common = {'buyi': True, 'year': it['year'], 'year_basis': it.get('basis'), 'year_note': it.get('ynote'),
                  'year_range': it.get('range'), 'year_disputed': False, 'year_alt': [], 'place': None, 'place_note': None,
                  'people': [], 'source': {'dataset': SRC_NAME, 'vol': '補遺', 'url': url, 'index': it['n']}, 'source2': None,
                  'variants': [], 'variants_status': '單源（補遺），待以第二來源校對',
                  'glyph_note': '照錄維基文庫原頁字形與標點，未經轉換', 'notes': '；'.join(it['notes']) or None, 'notes_status': '維基文庫原頁注' if it['notes'] else None}
        doubt = re.search(r'（[^）]*(或謂|一說|或云|非東坡)[^）]*）', it['title'])
        if doubt:
            common['attribution_note'] = doubt.group(0).strip('（）')
        if it['kind'] == 'shi':
            add['shi'].append({'id': f'shi-b{it["n"]:04d}', 'title': it['title'], 'text': lines_verse(it['body']), **common})
        elif it['kind'] == 'ci':
            m = re.match(r'([^（ ]+)', it['title'])
            text = lines_verse(it['body'])
            add['ci'].append({'id': f'ci-b{it["n"]:04d}', 'cipai': m.group(1) if m else it['title'], 'first_line': re.split(r'[，。、？！]', text[0])[0] if text else '',
                              'title': it['title'], 'preface': None, 'text': text, 'fragment': False, 'tags': ['補遺'], **common})
        else:
            add['wen'].append({'id': f'wen-b{it["n"]:04d}', 'title': it['title'], 'subtitle': None, 'category': wen_category(it['title']),
                               'vol': '補遺', 'text': [p for p in it['body'].split('\n') if p.strip()], 'title_inferred': False,
                               'missing_chars': 0, 'text_punct': None, 'punct': None, **common})
    for k in data:
        data[k] += add[k]
        json.dump(data[k], open(os.path.join(ROOT, 'data', k + '.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(report, open(os.path.join(ROOT, 'reports', 'buyi.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    for k in ('shi', 'ci', 'wen'):
        r = [x for x in report if x['kind'] == k]
        a = add[k]
        from collections import Counter
        print(k, '補遺', len(r), '重出', sum(1 for x in r if x['status'] == '重出'), '新增', len(a), '繫年', Counter(w['year_basis'] for w in a))


if __name__ == '__main__':
    main()
