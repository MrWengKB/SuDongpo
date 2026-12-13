#!/usr/bin/env python3
"""下載維基百科人物、今地名條目 wikitext 到 raw/wiki/<id>.txt（供人物頁引首段、地圖取座標）。"""
import json, os, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'raw', 'wiki')
UA = 'SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)'
TITLES = {
    'su-xun': '苏洵', 'su-zhe': '苏辙', 'wang-fu': '王弗', 'wang-runzhi': '王闰之', 'wang-chaoyun': '王朝雲',
    'ouyang-xiu': '欧阳修', 'wang-anshi': '王安石', 'huang-tingjian': '黄庭坚', 'qin-guan': '秦观',
    'foyin': '佛印 (宋朝)', 'chen-zao': '陈慥',
    'p-meishan': '眉山市', 'p-bianjing': '开封市', 'p-fengxiang': '宝鸡市', 'p-hangzhou': '杭州市',
    'p-mizhou': '诸城市', 'p-xuzhou': '徐州市', 'p-huzhou': '湖州市', 'p-huangzhou': '黄冈市',
    'p-jinling': '南京市', 'p-changzhou': '常州市', 'p-dengzhou': '蓬莱区', 'p-yingzhou': '阜阳市',
    'p-yangzhou': '扬州市', 'p-dingzhou': '定州市', 'p-huizhou': '惠州市', 'p-danzhou': '儋州市',
}


def main():
    os.makedirs(OUT, exist_ok=True)
    todo = {k: t for k, t in TITLES.items() if not os.path.exists(os.path.join(OUT, k + '.txt'))}
    if not todo:
        return
    q = urllib.parse.urlencode({'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main',
                                'redirects': 1, 'format': 'json', 'formatversion': 2, 'titles': '|'.join(todo.values())})
    for attempt in range(6):
        try:
            req = urllib.request.Request('https://zh.wikipedia.org/w/api.php?' + q, headers={'User-Agent': UA})
            d = json.load(urllib.request.urlopen(req, timeout=60))
            break
        except Exception as e:
            print('retry', e); time.sleep(20 * (attempt + 1))
    norm = {}
    for n in d['query'].get('normalized', []) + d['query'].get('redirects', []):
        norm[n['from']] = n['to']
    pages = {p['title']: p for p in d['query']['pages']}
    for k, t in todo.items():
        tt = t
        while tt in norm:
            tt = norm[tt]
        p = pages.get(tt)
        if not p or 'revisions' not in p:
            print('MISSING', k, t); continue
        with open(os.path.join(OUT, k + '.txt'), 'w', encoding='utf8') as f:
            f.write('#TITLE ' + p['title'] + '\n' + p['revisions'][0]['slots']['main']['content'])
        print(k, p['title'], len(p['revisions'][0]['slots']['main']['content']))


if __name__ == '__main__':
    main()
