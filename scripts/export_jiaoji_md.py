"""把詩、詞、文的校記匯出為便於閱讀的 Markdown（每體一檔，文按卷分檔）。"""
import json, re, collections, os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else 'reports'
SHORT = {'《東坡全集》補遺（維基文庫）': '《東坡全集》補遺', '《全宋詞》（chinese-poetry 數據）': '《全宋詞》',
         '《全宋詩》（chinese-poetry 數據）': '《全宋詩》', 'Werneror/Poetry 本': 'Werneror/Poetry 本',
         '《東坡全集》維基文庫標點本': '維基文庫標點本《東坡全集》'}
CN = '〇一二三四五六七八九'
def cnum(n):
    n = int(n)
    if n < 10: return CN[n]
    if n < 20: return '十' + (CN[n % 10] if n % 10 else '')
    if n < 100: return CN[n // 10] + '十' + (CN[n % 10] if n % 10 else '')
    r = CN[n // 100] + '百'; m = n % 100
    if not m: return r
    return r + ('〇' + CN[m] if m < 10 else ('一' if m < 20 else '') + cnum(m) if m >= 10 else '')
def vnum(v):
    m = re.search(r'\d+', v or ''); return int(m.group()) if m else 9999
def src(ss): return '、'.join(SHORT.get(s, re.sub(r'^維基文庫〈(.*)〉$', r'維基文庫本〈\1〉', s)) for s in ss)
def clip(t, n=24):
    return t if len(t) <= n else t[:12] + '……' + t[-6:] + f'（共 {len(t)} 字）'
def line(j):
    if j.get('whole'):
        return '- ' + j['context'] + '：' + src(j['sources']) + '整段作「' + j['other'] + '」'
    ctx = j['context']
    m = re.search(r'〔(.*?)〕', ctx)
    pre, post = (ctx[:m.start()], ctx[m.end():]) if m else (ctx, '')
    pre, post = pre[-8:], post[:8]
    base = clip(j['siku'])
    mid = ('**' + base + '**') if base else '〔 〕'
    s = '- 「……' + pre + mid + post + '……」' + src(j['sources'])
    if j['other']: s += '又作「' + clip(j['other']) + '」'
    else: s += '無「' + base + '」'
    if not base: s += '（底本無此字）'
    if max(len(j['siku']), len(j['other'])) > 24: s += '　*〔大段出入，多為分篇或附文不同，宜核原書〕*'
    return s
def head(w):
    t = w.get('title_siku') or w['title']
    return '#### ' + t.replace('\n', ' ') + (f'（{w["year"]}）' if w.get('year') else '')
def summary(name, base, works, extra=''):
    js = [j for w in works for j in w['jiaoji']]
    wit = collections.Counter(SHORT.get(s, s) for j in js for s in j['sources'])
    pairs = collections.Counter((j['siku'] or '〔無〕', j['other'] or '〔無〕') for j in js)
    out = [f'# 蘇軾{name}異文校記', '',
           f'- 底本：{base}', f'- 校本：' + '；'.join(f'{k}（{v} 條）' for k, v in wit.most_common()),
           f'- 共 {len(js)} 條，涉及 {len(works)} 篇。', '- 體例：引底本上下文，**粗體**為底本文字，後列他本異文。同字異體不出校。']
    if extra: out.append(extra)
    out += ['', '**最常見的異文（底本 → 他本）**', '',
            '、'.join(f'{a}→{b}（{n}）' for (a, b), n in pairs.most_common(20)), '']
    return out
def body(groups):
    out = []
    for g, ws in groups:
        out += ['', '## ' + g, '']
        for w in ws:
            out += [head(w)] + [line(j) for j in w['jiaoji']] + ['']
    return out
def write(fn, lines):
    open(os.path.join(OUT, fn), 'w', encoding='utf-8').write('\n'.join(lines) + '\n'); print(fn, len(lines))

# 詞
ci = [w for w in json.load(open('data/ci.json')) if w.get('jiaoji')]
zhu = sorted([w for w in ci if w.get('zhu')], key=lambda w: w['zhu']['order'])
rest = [w for w in ci if not w.get('zhu')]
groups = collections.OrderedDict()
for w in zhu: groups.setdefault('朱本' + w['zhu']['vol'], []).append(w)
if rest: groups['朱本未收（以補遺或《全宋詞》為底本）'] = rest
write('異文_詞.md', summary('詞', '朱祖謀《東坡樂府》（古騰堡計劃 #24028）；朱本未收者以《東坡全集》補遺、《全宋詞》為底本', ci) + body(groups.items()))
# 詩
shi = [w for w in json.load(open('data/shi.json')) if w.get('jiaoji')]
shi.sort(key=lambda w: vnum((w.get('siku') or {}).get('vol')))
groups = collections.OrderedDict()
for w in shi:
    groups.setdefault('卷' + cnum(vnum(w['siku']['vol'])) if w.get('siku') else '四庫本未收，以《東坡全集》補遺為底本', []).append(w)
write('異文_詩.md', summary('詩', '四庫全書本《東坡全集》（維基文庫）；四庫本未收者以維基文庫《東坡全集》補遺為底本', shi) + body(groups.items()))
# 文：按卷分檔
wen = [w for w in json.load(open('data/wen.json')) if w.get('jiaoji')]
wen.sort(key=lambda w: vnum(w.get('vol')))
RANGES = [(33, 60), (61, 90), (91, 9999)]
for a, b in RANGES:
    ws = [w for w in wen if a <= vnum(w.get('vol')) <= b]
    if not ws: continue
    groups = collections.OrderedDict()
    for w in ws: groups.setdefault('卷' + cnum(vnum(w['vol'])) if vnum(w['vol']) < 9999 else '其他', []).append(w)
    hi = max(vnum(w['vol']) for w in ws)
    rng = f'卷{cnum(a)}至卷{cnum(hi)}'
    write(f'異文_文_{rng}.md', summary(f'文（{rng}）', '四庫全書本《東坡全集》（維基文庫）', ws,
          f'- 全部文共 {sum(len(w["jiaoji"]) for w in wen)} 條，分 {len(RANGES)} 檔。') + body(groups.items()))
