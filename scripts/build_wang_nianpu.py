#!/usr/bin/env python3
"""王宗稷《東坡先生年譜》：取自維基文庫《東坡全集 (四庫全書本)》卷首（raw/dpqj/000.txt），
按年分段，原文掛到 data/timeline.json 各年的 wang 欄。只做機械清理（模板、全形空格），不改字。
{{SKchar}}（四庫本無法編碼之字）作 □。景祐三年丙子（1036）一段併入 1037 年（本站以公曆生年 1037 起）。
執行順序：build_timeline_refs.py 之後。
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_wen import clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAN, ZHI = '甲乙丙丁戊己庚辛壬癸', '子丑寅卯辰巳午未申酉戌亥'
ZHI_ALT = {'夘': '卯'}
GAN_ALT = {'巳': '己', '已': '己'}  # 四庫本「二年巳未」「四年已巳」，天干誤作巳／已
HEAD = re.compile(r'^(?:\S*皇帝)?(?:\S{2,4})?[元一二三四五六七八九十]{1,2}年([甲乙丙丁戊己庚辛壬癸巳已])([子丑寅卯夘辰巳午未申酉戌亥])$')
URL = 'https://zh.wikisource.org/wiki/%E6%9D%B1%E5%9D%A1%E5%85%A8%E9%9B%86_(%E5%9B%9B%E5%BA%AB%E5%85%A8%E6%9B%B8%E6%9C%AC)'


def gz_year(g, z, after):
    z = ZHI_ALT.get(z, z)
    g = GAN_ALT.get(g, g)
    for y in range(after, after + 60):
        if GAN[(y - 4) % 10] == g and ZHI[(y - 4) % 12] == z:
            return y


def parse():
    s = open(os.path.join(ROOT, 'raw', 'dpqj', '000.txt'), encoding='utf8').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    lines = [clean(l)[0] for l in s.split('\n')]
    lines = [l for l in lines if l]
    start = lines.index('東坡先生年譜') + 1
    end = lines.index('東坡先生年譜', start) if '東坡先生年譜' in lines[start:] else len(lines)
    out, year = {}, None
    for l in lines[start:end]:
        m = HEAD.match(l)
        if m:
            year = gz_year(m.group(1), m.group(2), 1036 if year is None else year + 1)
            continue
        if year is None:
            continue
        out.setdefault(max(year, 1037), []).append(l)
    return out


def main():
    by = parse()
    assert min(by) == 1037 and max(by) <= 1102, (min(by), max(by))
    p = os.path.join(ROOT, 'data', 'timeline.json')
    tl = json.load(open(p, encoding='utf8'))
    n = 0
    for t in tl:
        t['wang'] = {'text': by[t['year']], 'source': '王宗稷《東坡先生年譜》（《東坡全集》四庫全書本卷首，維基文庫）', 'url': URL} if t['year'] in by else None
        n += bool(t['wang'])
    json.dump(tl, open(p, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('王譜分年', len(by), '；掛上年表', n, '年；字數', sum(len(x) for v in by.values() for x in v))


if __name__ == '__main__':
    main()
