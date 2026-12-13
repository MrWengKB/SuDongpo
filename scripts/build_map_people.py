#!/usr/bin/env python3
"""行跡地圖與人物頁數據。

地點：座標取維基百科今地名條目的 {{coord}}（raw/wiki/p-*.txt）；居留年份由 data/timeline.json 逐年地點計算。
  鳳翔、黃州、儋州（中和鎮）無專條座標，分取寶雞市、黃岡市、儋州市條目座標，標「示意」。
底圖：Natural Earth 1:50m 陸地、河流、湖泊（公有領域），投影後存 data/basemap.json。
人物：首段引自維基百科（CC BY-SA 4.0，s2tw 轉繁）；字、號由首段機械抽出，用作檢索詞；
  再於本站年表事件、王宗稷《年譜》原文、詞題序中檢索其名與字號，列出出處。不另撰關係、生平。
執行順序：build_wang_nianpu.py 之後。
"""
import json, math, os, re, sys
import opencc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_timeline_refs import strip_wiki

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_S2T = opencc.OpenCC('s2tw')
KEEP = set('游')  # OpenCC 會把人名「少游」轉成「少遊」，原文作「游」者照留


class _Conv:
    def convert(self, s):
        t = _S2T.convert(s)
        if len(t) != len(s):
            return t
        return ''.join(a if a in KEEP else b for a, b in zip(s, t))


S2T = _Conv()
WIKI = os.path.join(ROOT, 'raw', 'wiki')
NE = os.path.join(ROOT, 'raw', 'ne')
APPROX = {'fengxiang': '鳳翔府治在今寶雞市鳳翔區，此取寶雞市座標示意',
          'huangzhou': '黃州在今黃岡市黃州區，此取黃岡市座標',
          'danzhou': '昌化軍治在今儋州市中和鎮，此取儋州市座標示意'}
LON0, LON1, LAT0, LAT1 = 101.5, 124.5, 17.5, 40.5
K = 40.0
COSL = math.cos(math.radians((LAT0 + LAT1) / 2))


def proj(lon, lat):
    return round((lon - LON0) * K * COSL, 1), round((LAT1 - lat) * K, 1)


def wtitle(text):
    return S2T.convert(text.split('\n', 1)[0].replace('#TITLE ', '').strip())


def parse_coord(text):
    m = re.search(r'\{\{coord\|([^}]*)\}\}', text, re.I)
    if m:
        a = [x.strip() for x in m.group(1).split('|')]
        nums = []
        for x in a:
            if x in ('N', 'S', 'E', 'W'):
                nums.append(x)
            elif re.fullmatch(r'-?\d+(\.\d+)?', x) or x == '':
                nums.append(x)
            else:
                break
        if 'N' in nums:
            i = nums.index('N'); j = nums.index('E')
            dms = lambda xs: sum(float(v or 0) / 60 ** k for k, v in enumerate(xs))
            return dms(nums[:i]), dms(nums[i + 1:j])
        return float(nums[0]), float(nums[1])
    g = {k: float(v) for k, v in re.findall(r'(latd|latm|lats|longd|longm|longs)\s*=\s*([\d.]+)', text)}
    return g['latd'] + g.get('latm', 0) / 60 + g.get('lats', 0) / 3600, g['longd'] + g.get('longm', 0) / 60 + g.get('longs', 0) / 3600


def rings(geom):
    if geom['type'] == 'Polygon':
        return geom['coordinates']
    if geom['type'] == 'MultiPolygon':
        return [r for p in geom['coordinates'] for r in p]
    if geom['type'] == 'LineString':
        return [geom['coordinates']]
    if geom['type'] == 'MultiLineString':
        return geom['coordinates']
    return []


def inside(r, pad=3):
    return any(LON0 - pad <= x <= LON1 + pad and LAT0 - pad <= y <= LAT1 + pad for x, y in r)


def path(rs, close):
    out = []
    for r in rs:
        pts = [proj(x, y) for x, y in r]
        out.append('M' + 'L'.join(f'{x},{y}' for x, y in pts) + ('Z' if close else ''))
    return ''.join(out)


def basemap():
    land = json.load(open(os.path.join(NE, 'ne_50m_land.geojson')))
    rivers = json.load(open(os.path.join(NE, 'ne_50m_rivers_lake_centerlines.geojson')))
    lakes = json.load(open(os.path.join(NE, 'ne_50m_lakes.geojson')))
    land_r = [r for f in land['features'] for r in rings(f['geometry']) if inside(r, 15)]
    riv = [r for f in rivers['features'] for r in rings(f['geometry']) if inside(r, 0)]
    lk = [r for f in lakes['features'] for r in rings(f['geometry']) if inside(r, 0)]
    w, h = proj(LON1, LAT0)
    return {'width': w, 'height': h, 'land': path(land_r, True), 'rivers': path(riv, False), 'lakes': path(lk, True),
            'source': 'Natural Earth 1:50m（公有領域）'}


def lead(text):
    body = re.sub(r'^#TITLE.*\n', '', text)
    body = re.sub(r'\{\{zy\|([^|}]*)[^}]*\}\}', r'\1', body)
    body = re.sub(r'-\{(?:[^{}|]*\|)?([^{}]*)\}-', r'\1', body)
    body = re.sub(r'\{\{(?:[^{}]|\{\{[^{}]*\}\})*\}\}', lambda m: m.group(0) if m.group(0).startswith('{{bd') else '', body, flags=re.S)
    for para in body.split('\n'):
        if "'''" in para and not para.startswith(('|', '{', '[[File', '[[Image', '[[文件', '[[檔案')):
            return para
    return ''


def main():
    tl = json.load(open(os.path.join(ROOT, 'data', 'timeline.json'), encoding='utf8'))
    places = json.load(open(os.path.join(ROOT, 'data', 'places.json'), encoding='utf8'))
    years = {}
    for t in tl:
        for p in t['place']:
            years.setdefault(p, []).append(t['year'])
    for p in places:
        raw = open(os.path.join(WIKI, 'p-' + p['id'] + '.txt'), encoding='utf8').read()
        lat, lng = parse_coord(raw)
        p['lat'], p['lng'] = round(lat, 4), round(lng, 4)
        p['x'], p['y'] = proj(lng, lat)
        p['modern_name'] = wtitle(raw)
        p['coord_source'] = '維基百科〈' + p['modern_name'] + '〉'
        p['coord_note'] = APPROX.get(p['id'])
        p['years'] = years.get(p['id'], [])
        p.pop('periods', None)
    route = []
    for t in tl:
        for p in t['place']:
            if not route or route[-1]['place'] != p:
                route.append({'place': p, 'year': t['year']})
    json.dump(places, open(os.path.join(ROOT, 'data', 'places.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    bm = basemap(); bm['route'] = route
    json.dump(bm, open(os.path.join(ROOT, 'data', 'basemap.json'), 'w', encoding='utf8'), ensure_ascii=False)

    people = json.load(open(os.path.join(ROOT, 'data', 'people.json'), encoding='utf8'))
    ci = json.load(open(os.path.join(ROOT, 'data', 'ci.json'), encoding='utf8'))
    for p in people:
        f = os.path.join(WIKI, p['id'] + '.txt')
        keys = [p['name']]
        p['bio'] = None
        if os.path.exists(f):
            raw = open(f, encoding='utf8').read()
            ld = lead(raw)
            bd = re.search(r'\{\{bd\|([^}]*)\}\}', ld)
            yrs = re.findall(r'(\d{3,4})年', bd.group(1)) if bd else []
            text = S2T.convert(strip_wiki(re.sub(r'\{\{bd\|[^}]*\}\}', '', ld))).strip()
            text = re.sub(r'（\s*[，,]?\s*）', '', text)
            title = wtitle(raw)
            p['bio'] = {'text': text, 'source': '維基百科〈' + title + '〉', 'license': 'CC BY-SA 4.0',
                        'url': 'https://zh.wikipedia.org/wiki/' + title}
            p['years'] = '–'.join(yrs[:2]) if len(yrs) >= 2 else None
            for m in re.finditer(r'(?:字|號|号|自號|法號|諡號|謚號|諡|謚)[「『]?([一-鿿]{2,4}?)[」』]?(?=[，。、；）(（]|$)', text):
                k = m.group(1)
                if k not in keys and len(k) >= 2 and not k.startswith('曰'):
                    keys.append(k)
        else:
            p['years'] = None
            p['bio_note'] = '維基百科無專條'
        p['keys'] = keys
        p.pop('zi_hao', None); p.pop('relation', None)
        hits = []
        for t in tl:
            for e in t['events']:
                if any(k in e['text'] for k in keys):
                    hits.append({'kind': '年表', 'year': t['year'], 'text': e['text']})
            if t.get('wang'):
                for para in t['wang']['text']:
                    ms = list(re.finditer('|'.join(map(re.escape, keys)), para))
                    if ms:  # 每段一條：由首次至末次出現，前後各留 24 字，最長 160 字
                        a = max(0, ms[0].start() - 24)
                        b = min(len(para), max(ms[-1].end() + 24, a + 1), a + 160)
                        hits.append({'kind': '王譜', 'year': t['year'], 'text': ('…' if a else '') + para[a:b] + ('…' if b < len(para) else '')})
        for w in ci:
            s = (w.get('title') or '') + (w.get('preface') or '')
            if any(k in s for k in keys):
                hits.append({'kind': '詞', 'year': w.get('year'), 'id': w['id'], 'text': w['title'] if w.get('title') else w['cipai']})
        p['mentions'] = hits
    json.dump(people, open(os.path.join(ROOT, 'data', 'people.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    for p in people:
        print(p['name'], p['years'], p['keys'], len(p['mentions']), (p['bio'] or {}).get('text', '')[:50])


if __name__ == '__main__':
    main()
