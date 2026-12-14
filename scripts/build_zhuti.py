#!/usr/bin/env python3
"""生成 data/zhuti.json：主題頁。

原則（主人 2026-12-14 定）：本站不自行歸納主題，只彙集有出處的說法。
每條引文照錄所據文本，並由本腳本逐字核對（去掉標點、空白、維基標記後比對），核對不到即報錯。
- 古人評論：取維基文庫頁面原文（raw/zhuti/，由本腳本 --fetch 下載，不入庫）。
- 蘇軾自述：取本站 data/ 中的作品正文。
各主題只寫一句中性的說明，指出這些說法談的是甚麼，不加評斷。現代學者的論述，須讀到原書原文才收，尚待補。

用法：python3 scripts/build_zhuti.py [--fetch]
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'zhuti')
WS = 'https://zh.wikisource.org/zh-hant/'

SOURCES = {
    'rjch': dict(name='王國維《人間詞話》（維基文庫匯本）', title='人間詞話', file='人間詞話.txt'),
    'hsh': dict(name='《後山詩話》（題陳師道撰）', title='後山詩話', file='後山詩話.txt'),
    'clsh': dict(name='嚴羽《滄浪詩話·詩辨》', title='滄浪詩話/卷1', file='滄浪詩話_卷1.txt'),
    'bjmz': dict(name='王灼《碧雞漫志》卷二', title='碧雞漫志/2', file='碧雞漫志_2.txt'),
    'songshi': dict(name='《宋史》卷三百三十八〈蘇軾傳〉', title='宋史 (維基文庫點校本)/卷338', file='songshi338.txt'),
    'tao': dict(name='蘇轍〈子瞻和陶淵明詩集引〉', title='子瞻和陶淵明詩集引', file='tao.txt'),
    'hy': dict(name='胡寅〈酒邊詞序〉（向子諲《酒邊詞》卷首，四庫全書本）', title='酒邊詞 (四庫全書本)/原序', file='jiubian.txt', render=True),
}

# 每條：(來源, 引文, 附註)；來源為 SOURCES 鍵，或 'work:<id>'（本站作品）
THEMES = [
    dict(id='kuangda', title='曠達', intro='以下說法談蘇軾面對貶謫時的胸襟，及其詞的「曠」。', quotes=[
        ('songshi', '居三年，泊然無所蒂芥，人無賢愚，皆得其歡心。', '指在惠州的三年。'),
        ('rjch', '東坡之詞曠，稼軒之詞豪。無二人之胸襟而學其詞，猶東施之效捧心也。', '匯本第四四則。'),
        ('rjch', '東坡之曠在神，白石之曠在貌。', '匯本第五七則。'),
        ('work:shi-2624', '心似已灰之木，身如不系之舟。問汝平生功業，黃州惠州儋州。', '蘇軾自述。'),
    ], works=['ci-0062', 'shi-2624']),
    dict(id='shiweici', title='詞風之變（「以詩為詞」）', intro='以下說法談蘇軾改變詞的寫法：有人稱許，有人認為不合詞的本色。', quotes=[
        ('hy', '及眉山蘇氏，一洗綺羅香澤之態，擺脱綢繆宛轉之度，使人登髙望逺，舉首髙歌，而逸懷浩氣超然乎塵垢之外。', '原文無標點，標點為本站所加。'),
        ('bjmz', '東坡先生非心醉於音律者，偶爾作歌，指出向上一路，新天下耳目，弄筆者始知自振。', None),
        ('bjmz', '東坡先生以文章餘事作詩，溢而作詞曲，高處出神入天，平處尚臨鏡笑春，不顧儕輩。', None),
        ('hsh', '退之以文為詩，子瞻以詩為詞，如教坊雷大使之舞，雖極天下之工，要非本色。', '《四庫全書總目》該書提要疑此書非陳師道所作，見下條。'),
        ('hsh', '今考其中於蘇軾、黃庭堅、秦觀俱有不滿之詞，殊不類師道語。', '《四庫全書總目》提要（維基文庫該頁卷首【題解】）。'),
    ], works=['ci-0020', 'ci-0012']),
    dict(id='shifeng', title='詩風：自出己意', intro='以下說法談蘇軾詩在宋詩中的位置。', quotes=[
        ('clsh', '國初之詩尚沿襲唐人：王黃州學白樂天，楊文公劉中山學李商隱，盛文肅學韋蘇州，歐陽公學韓退之古詩，梅聖俞學唐人平澹處，至東坡山谷始自出己意以爲詩，唐人之風變矣。', None),
        ('hsh', '王介甫以工，蘇子瞻以新，黃魯直以奇。', None),
        ('rjch', '東坡之詩不隔，山谷則稍隔矣。', '匯本第四〇則。'),
    ], works=[]),
    dict(id='wenlun', title='論文：行雲流水', intro='蘇軾論作文，以及《宋史》本傳的評價。', quotes=[
        ('work:wen-0687', '大畧如行雲流水，初無定質，但常行於所當行，常止於不可不止，文理自然，姿態横生。', '蘇軾評謝民師之文。'),
        ('work:wen-2003', '吾文如萬斛泉源，不擇地皆可出，在平地滔滔汩汩，雖一日千里無難。', '蘇軾自評。'),
        ('songshi', '嘗自謂：「作文如行雲流水，初無定質，但常行於所當行，止於所不可不止。」雖嬉笑怒駡之辭，皆可書而誦之。其體渾涵光芒，雄視百代，有文章以來，蓋亦鮮矣。', None),
    ], works=[]),
    dict(id='shihua', title='詩畫一律', intro='蘇軾論詩與畫的關係。', quotes=[
        ('work:shi-1486', '論畫以形似，見與兒童鄰。賦詩必此詩，定非知詩人。詩畫本一律，天工與清新。', None),
        ('work:wen-b1480', '味摩詰之詩，詩中有畫。觀摩詰之畫，畫中有詩。', None),
    ], works=[], links=[('#/shuhua', '書畫目錄')]),
    dict(id='suweiya', title='以俗為雅', intro='蘇軾論作詩用事、用語。', quotes=[
        ('work:wen-b1237', '詩須要有為而作，用事當以故為新，以俗為雅。好奇務新，乃詩之病。', None),
    ], works=[], links=[('#/yixiang', '意象頁「特色意象」組（本站統計：蘇詩多用而同代少用的名物）')]),
    dict(id='taoyuanming', title='追和陶淵明', intro='蘇軾晚年遍和陶詩。蘇轍的〈引〉轉述蘇軾來信，並說出自己的疑問。', quotes=[
        ('tao', '古之詩人有擬古之作矣，未有追和古人者也。追和古人，則始於東坡。吾於詩人，無所甚好，獨好淵明之詩。', '蘇轍引蘇軾來信。'),
        ('tao', '吾今真有此病而不蚤自知，半生出仕，以犯世患，此所以深服淵明，欲以晚節師範其萬一也。', '同上。'),
        ('tao', '嗟夫！淵明不肯為五斗米一束帶見鄉里小兒，而子瞻出仕三十餘年，為獄吏所折困，終不能悛，以陷於大難，乃欲以桑榆之末景，自托於淵明，其誰肯信之？', '蘇轍語。'),
        ('work:ci-0123', '夢中了了醉中醒。只淵明。是前生。', '蘇軾詞。'),
    ], works=[], links=[('#/yixiang/' + urllib.parse.quote('淵明'), '意象「淵明」')]),
    dict(id='xiongdi', title='兄弟', intro='蘇軾寫給、寫到弟弟蘇轍（子由）的文字。', quotes=[
        ('work:ci-0012', '丙辰中秋，歡飲達旦，大醉。作此篇，兼懷子由', '〈水調歌頭〉小序。'),
        ('work:wen-b1312', '今日情味雖差勝彭城，然不若同歸林下，夜雨對床，乃為樂耳。', None),
        ('rjch', '若屯田之《八聲甘州》，東坡之《水調歌頭》，則佇興之作，格髙千古，不能以常調論也。', '匯本第二一則，論〈水調歌頭〉。'),
    ], works=[], links=[('#/people', '人物頁')]),
    dict(id='yongwu', title='詠物', intro='王國維論蘇軾的詠物詞。', quotes=[
        ('rjch', '詠物之詞，自以東坡《水龍吟》最工，邦卿《雙雙燕》次之。', '匯本第三八則。'),
        ('rjch', '東坡《水龍吟》詠楊花，和均而似元唱。章質夫詞，原唱而似和均。才之不可強也如是！', '匯本第三七則。'),
    ], works=['ci-0003']),
    dict(id='jituo', title='〈卜算子〉有無寄託', intro='〈卜算子·缺月掛疏桐〉是否別有寓意，前人意見不一。', quotes=[
        ('rjch', '固哉，皋文之爲詞也！飛卿《菩薩蠻》、永叔《蝶戀花》、子瞻《卜算子》，皆興到之作，有何命意？皆被皋文深文羅織。', '匯本第三四則。皋文即張惠言，其《詞選》以寄託解此詞。'),
        ('rjch', '阮亭《花草蒙拾》謂：「坡公命宮磨蠍，生前爲王珪舒亶輩所苦，身後又硬受此差排。」由今觀之，受差排者，獨一坡公已耶？', '同上。阮亭即王士禎。'),
    ], works=['ci-0108']),
]

PUNCT = re.compile(r'[\s，。、；：？！「」『』《》〈〉（）()\[\]【】—…·．,.;:?!\'"①②③④⑤⑥⑦⑧⑨⑩]')


def clean_wiki(t):
    t = re.sub(r'\{\{ProperNoun\|([^}]*)\}\}', r'\1', t)
    t = re.sub(r'\{\{WavyBookMark\|([^}]*)\}\}', r'\1', t)
    t = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', t)
    t = re.sub(r'-\{([^}]*)\}-', r'\1', t)
    t = re.sub(r'\{\{[^{}]*\}\}', '', t)
    return t


def strip(t):
    return PUNCT.sub('', t).replace('​', '')


def fetch():
    os.makedirs(RAW, exist_ok=True)
    for s in SOURCES.values():
        q = urllib.parse.quote(s['title'])
        url = 'https://zh.wikisource.org/w/index.php?title=%s&action=%s' % (q, 'render' if s.get('render') else 'raw')
        t = urllib.request.urlopen(url, timeout=60).read().decode('utf-8')
        if s.get('render'):
            t = re.sub(r'<style.*?</style>', '', t, flags=re.S)
            t = re.sub(r'\s+', '', html.unescape(re.sub(r'<[^>]+>', '', t)))
        open(os.path.join(RAW, s['file']), 'w', encoding='utf-8').write(t)
        time.sleep(5)


def main():
    if '--fetch' in sys.argv:
        fetch()
    works = {}
    for k in ('ci', 'shi', 'wen'):
        for w in json.load(open(os.path.join(ROOT, 'data', k + '.json'), encoding='utf-8')):
            works[w['id']] = (k, w)
    texts = {k: strip(clean_wiki(open(os.path.join(RAW, s['file']), encoding='utf-8').read())) for k, s in SOURCES.items()}
    out = []
    bad = 0
    for th in THEMES:
        qs = []
        for src, quote, note in th['quotes']:
            if src.startswith('work:'):
                wid = src[5:]
                kind, w = works[wid]
                body = (w.get('preface') or '') + (w.get('subtitle') or '') + ''.join(w.get('text_punct') or w['text'])
                ok = strip(quote) in strip(body)
                qs.append(dict(text=quote, note=note, work=dict(id=wid, kind=kind, title=w['title'], year=w.get('year'))))
            else:
                ok = strip(quote) in texts[src]
                s = SOURCES[src]
                qs.append(dict(text=quote, note=note, src=dict(name=s['name'], url=WS + urllib.parse.quote(s['title']))))
            if not ok:
                bad += 1
                print('核對不到：', th['title'], src, quote[:30])
        ws = []
        for wid in th.get('works', []):
            kind, w = works[wid]
            ws.append(dict(id=wid, kind=kind, title=w['title'], year=w.get('year')))
        out.append(dict(id=th['id'], title=th['title'], intro=th['intro'], quotes=qs, works=ws, links=th.get('links', [])))
    if bad:
        sys.exit('有 %d 條引文核對不到，未寫出' % bad)
    json.dump(dict(generated='2026-12-14', themes=out), open(os.path.join(ROOT, 'data', 'zhuti.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(out), '個主題，', sum(len(t['quotes']) for t in out), '條引文，全部核對無誤')


if __name__ == '__main__':
    main()
