#!/usr/bin/env python3
"""生成 data/shiren.json：時人紀念、評價蘇軾之文。

「時人」：與蘇軾同時、與他有交往的人（親屬、師長、門人、同僚）所寫的文字。
後世之作（宋孝宗贊與贈官制、《宋史》本傳等）不收；《宋史》只用來轉述原文已佚的時人言行，標明是《宋史》所記。

原則（同本站詩文）：
- 原文零生成：全文由本腳本從維基文庫頁面（四庫全書本為主）截取，不手打、不補字、不改字。
  篇的起訖按篇題行截取，下一篇題行（{{SK anchor}} 或 spec 的 end）為止。
- 模板還原同 build_wen.py：{{SK notes}} → （原注）；{{YL|元祐六年}} → 元祐六年；{{SKchar|n}} → 本字或□。
- 標點：四庫本無標點。維基文庫另有有標點本者（如蘇轍〈亡兄子瞻端明墓誌銘〉四部叢刊本），以 build_punct_wen.seg_inserts
  按字對齊移入標點，用字仍照四庫本；兩本異文出校記。其餘照錄無標點原文，本站不自行斷句。
- 短評：引文由腳本按起訖字句自所據頁面截取，截取不到即報錯。
- 年份：篇中 {{YL}} 紀年換算為公元，在本站年表範圍（1037–1101）內者連到年表；寫作年份只用原文、原注或篇中紀年所示者。

用法：python3 scripts/build_shiren.py [--fetch]
  --fetch：自維基文庫資料庫轉儲取所需頁面，存 raw/shiren/（raw/ 不入庫）。
"""
import bz2
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'shiren')
IDX = os.path.join(ROOT, 'raw', 'dump', 'index.txt.bz2')
DUMP = 'https://dumps.wikimedia.org/zhwikisource/latest/zhwikisource-latest-pages-articles-multistream.xml.bz2'
UA = 'SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)'
WS = 'https://zh.wikisource.org/wiki/'

# 書：鍵 → (書名, 作者, 維基文庫頁名前綴)
BOOKS = {
    'lchj': ('《欒城後集》', '蘇轍', '欒城後集 (四庫全書本)/'),
    'lcsj': ('《欒城第三集》', '蘇轍', '欒城第三集 (四庫全書本)/'),
    'sgj': ('《山谷集》', '黃庭堅', '山谷集 (四庫全書本)/'),
    'jlj': ('《雞肋集》', '晁補之', '雞肋集 (四庫全書本)/'),
    'gxq': ('《姑溪居士前集》', '李之儀', '姑溪居士前集 (四庫全書本)/'),
    'gxh': ('《姑溪居士後集》', '李之儀', '姑溪居士後集 (四庫全書本)/'),
    'dxj': ('《道鄉集》', '鄒浩', '道鄉集 (四庫全書本)/'),
    'ksj': ('《柯山集》', '張耒', '柯山集 (四庫全書本)/'),
    'hhj': ('《淮海集》', '秦觀', '淮海集 (四庫全書本)/'),
    'xtj': ('《西臺集》', '畢仲游', '西臺集 (四庫全書本)/'),
    'wzj': ('《文忠集》', '歐陽修', '文忠集 (歐陽修, 四庫全書本)/'),
}
EDITION = '四庫全書本，維基文庫'

AUTHORS = {
    '蘇轍': dict(years='1039–1112', rel='弟'),
    '歐陽修': dict(years='1007–1072', rel='嘉祐二年知貢舉，蘇軾座主'),
    '黃庭堅': dict(years='1045–1105', rel='門人，「蘇門四學士」之一'),
    '秦觀': dict(years='1049–1100', rel='門人，「蘇門四學士」之一'),
    '晁補之': dict(years='1053–1110', rel='門人，「蘇門四學士」之一'),
    '張耒': dict(years='1054–1114', rel='門人，「蘇門四學士」之一'),
    '李之儀': dict(years='1048–1127？', rel='曾為蘇軾定州幕僚'),
    '鄒浩': dict(years='1060–1111', rel='同時士大夫'),
    '畢仲游': dict(years='1047–1121', rel='同時士大夫'),
    '李廌': dict(years='1059–1109', rel='門人，「蘇門六君子」之一'),
}

GROUPS = [
    ('muzhi', '墓誌、祭文、挽詞'),
    ('zan', '像贊'),
    ('shu', '書信、序引、薦狀'),
    ('tiba', '題跋、賦'),
]

# 篇目：id、群組、書、卷（頁名後綴）、篇題（頁中篇題行）、可選：start（以正文起首定位，用於同名「又」篇）、
# end（下一篇題行無 SK anchor 時指定）、label（本站顯示的篇題）、genre、date（寫作年份 (年, 依據)）、punct（有標點本頁名）、note
PIECES = [
    # 一、墓誌、祭文、挽詞
    dict(id='sz-muzhi', g='muzhi', book='lchj', vol='卷22', title='亡兄子瞻端明墓誌銘', genre='墓誌銘',
         punct=('亡兄子瞻端明墓誌銘', '《欒城集》四部叢刊本（維基文庫有標點本）'),
         note='蘇軾病中以書屬蘇轍：「即死，葬我嵩山下，子為我銘。」銘中記「明年閏六月癸酉，𦵏於汝州郟城縣釣臺鄉上瑞里」，即崇寧元年（1102）。'),
    dict(id='sz-ji1', g='muzhi', book='lchj', vol='卷20', title='祭亡兄端明文', genre='祭文'),
    dict(id='sz-ji2', g='muzhi', book='lchj', vol='卷20', title='再祭亡兄端明文', genre='祭文'),
    dict(id='cbz-ji', g='muzhi', book='jlj', vol='卷61', title='祭端明蘇公文', genre='祭文'),
    dict(id='lzy-wan', g='muzhi', book='gxq', vol='卷11', title='東坡挽詞', genre='挽詞'),
    # 二、像贊
    dict(id='htj-zhenzan', g='zan', book='sgj', vol='卷14', title='東坡先生真贊三首', genre='贊'),
    dict(id='htj-xiang1', g='zan', book='sgj', vol='卷27', title='題東坡像', genre='題跋'),
    dict(id='htj-xiang2', g='zan', book='sgj', vol='别集卷10', title='題東坡像', genre='題跋', label='題東坡像（別集）'),
    dict(id='cbz-zan', g='zan', book='jlj', vol='卷32', title='東坡先生真賛', genre='贊'),
    dict(id='lzy-zan', g='zan', book='gxq', vol='卷12', title='東坡先生贊', genre='贊'),
    dict(id='zh-zan', g='zan', book='dxj', vol='卷33', title='東坡横策像贊', genre='贊'),
    # 三、書信、序引、薦狀
    dict(id='oyx-mei', g='shu', book='wzj', vol='卷149', title='與梅聖俞', start='某啟承恵答蘇軾書', genre='書簡',
         label='與梅聖俞（嘉祐二年）', date=(1057, '四庫本原注「嘉祐二年」'),
         note='〈與梅聖俞〉四十餘通中的一通。梅堯臣把蘇軾的謝書轉給歐陽修，歐陽修讀後回信。'),
    dict(id='oyx-ju', g='shu', book='wzj', vol='卷112', title='舉蘇軾應制科狀', genre='薦狀', date=(1060, '四庫本原注「嘉祐五年」')),
    dict(id='qg-fu', g='shu', book='hhj', vol='卷30', title='荅傅彬老簡', genre='書簡',
         note='傅彬老來信稱蘇氏文章如蜀錦，秦觀回信辯之。'),
    dict(id='bzy-shu', g='shu', book='xtj', vol='卷08', title='上蘇子瞻學士書', genre='書'),
    dict(id='htj-shang', g='shu', book='sgj', vol='卷19', title='上蘇子瞻書二首', genre='書'),
    dict(id='sz-tao', g='shu', book='lchj', vol='卷21', title='子瞻和陶淵明詩集引', genre='引',
         punct=('子瞻和陶淵明詩集引', '維基文庫有標點本'), date=(1097, '篇末自署「紹聖四年十二月十九日海康城南東齋引」')),
    dict(id='sz-yimo', g='shu', book='lcsj', vol='卷02', title='題東坡遺墨巻後', genre='題跋'),
    # 四、題跋、賦（論蘇軾的書、畫、詩、詞）
    dict(id='htj-moxi', g='tiba', book='sgj', vol='卷01', title='東坡居士墨戲賦', genre='賦'),
    dict(id='htj-tao', g='tiba', book='sgj', vol='卷07', title='跋子瞻和陶詩', genre='詩'),
    dict(id='htj-maquan', g='tiba', book='sgj', vol='卷25', title='跋東坡所作馬券', genre='題跋'),
    dict(id='htj-daoshu', g='tiba', book='sgj', vol='卷25', title='題東坡書道術後', genre='題跋'),
    dict(id='htj-mushan', g='tiba', book='sgj', vol='卷26', title='跋子瞻木山詩', genre='題跋'),
    dict(id='htj-erzhi', g='tiba', book='sgj', vol='卷26', title='跋子瞻送二姪歸眉詩', genre='題跋'),
    dict(id='htj-zuiweng', g='tiba', book='sgj', vol='卷26', title='跋子瞻醉翁操', genre='題跋'),
    dict(id='htj-yuefu', g='tiba', book='sgj', vol='卷26', title='跋東坡樂府', genre='題跋', split='書王元之竹樓記後'),
    dict(id='htj-huashi', g='tiba', book='sgj', vol='卷27', title='跋東坡畫石', genre='題跋'),
    dict(id='htj-lunhua', g='tiba', book='sgj', vol='卷27', title='跋東坡論畫', genre='題跋'),
    dict(id='htj-zizhou', g='tiba', book='sgj', vol='卷29', title='題東坡字後', genre='題跋'),
    dict(id='htj-yinghuang', g='tiba', book='sgj', vol='卷29', title='跋東坡敘英皇事帖', genre='題跋'),
    dict(id='htj-shu', g='tiba', book='sgj', vol='卷29', title='跋東坡書', genre='題跋', end='跋東坡墨迹'),
    dict(id='htj-moji', g='tiba', book='sgj', vol='卷29', title='跋東坡墨迹', genre='題跋', end='題歐陽佃夫所收東坡大字巻尾'),
    dict(id='htj-dazi', g='tiba', book='sgj', vol='卷29', title='題歐陽佃夫所收東坡大字巻尾', genre='題跋'),
    dict(id='htj-xiaozi', g='tiba', book='sgj', vol='卷29', title='題東坡小字兩軸巻尾', genre='題跋', date=(1105, '跋末自署「崇寧四年五月丙午」，蘇軾卒後')),
    dict(id='htj-tiehou', g='tiba', book='sgj', vol='卷29', title='跋東坡帖後', genre='題跋'),
    dict(id='htj-shangl', g='tiba', book='sgj', vol='卷29', title='跋東坡與李商老帖', genre='題跋'),
    dict(id='htj-lunbi', g='tiba', book='sgj', vol='卷29', title='跋東坡論筆', genre='題跋'),
    dict(id='htj-yuanjing', g='tiba', book='sgj', vol='卷29', title='跋東坡書逺景樓賦後', genre='題跋'),
    dict(id='htj-motab', g='tiba', book='sgj', vol='卷29', title='書摹搨東坡書後', genre='題跋'),
    dict(id='htj-weizuo', g='tiba', book='sgj', vol='卷29', title='跋偽作東坡書簡', genre='題跋'),
    dict(id='htj-shuiliu', g='tiba', book='sgj', vol='卷29', title='跋東坡水陸賛', genre='題跋'),
    dict(id='htj-linhe', g='tiba', book='sgj', vol='卷29', title='跋自臨東坡和陶淵明詩', genre='題跋'),
    dict(id='htj-hutian', g='tiba', book='sgj', vol='卷30', title='跋子瞻祭胡屯田文', genre='題跋'),
    dict(id='htj-shi', g='tiba', book='sgj', vol='卷30', title='跋東坡詩', genre='題跋', end='跋歐陽元老王觀復楊明叔簡後'),
    dict(id='htj-xieshi', g='tiba', book='sgj', vol='外集卷09', title='書子瞻寫詩巻後', genre='題跋'),
    dict(id='htj-huazhu', g='tiba', book='sgj', vol='外集卷09', title='東坡畫竹贊', genre='贊'),
    dict(id='htj-shuti', g='tiba', book='sgj', vol='外集卷09', title='論子瞻書體', genre='題跋'),
    dict(id='htj-wangxy', g='tiba', book='sgj', vol='外集卷09', title='題子瞻與王宣義書後', genre='題跋'),
    dict(id='htj-sijiu', g='tiba', book='sgj', vol='别集卷10', title='䟦東坡思舊賦', genre='題跋'),
    dict(id='htj-zoushu', g='tiba', book='sgj', vol='别集卷10', title='為鄒松滋題子瞻畫', genre='題跋'),
    dict(id='htj-timu', g='tiba', book='sgj', vol='别集卷10', title='題蘇子瞻元祐題目帖', genre='題跋'),
    dict(id='htj-chaosan', g='tiba', book='sgj', vol='别集卷11', title='䟦東坡嘲巢三', genre='題跋'),
    dict(id='htj-hanshi', g='tiba', book='sgj', vol='别集卷11', title='䟦東坡書寒食詩', genre='題跋',
         note='即今臺北故宮藏〈寒食帖〉卷後黃庭堅跋。', links=[('#/shuhua/sf-001', '書畫：黃州寒食詩帖')]),
    dict(id='htj-haishi', g='tiba', book='sgj', vol='别集卷11', title='䟦東坡海市詩', genre='題跋'),
    dict(id='htj-yuanzhi', g='tiba', book='sgj', vol='别集卷11', title='䟦東坡與王元直夜坐帖', genre='題跋'),
    dict(id='htj-tiezhang', g='tiba', book='sgj', vol='别集卷11', title='䟦東坡鐵柱杖詩', genre='題跋'),
    dict(id='htj-dazi2', g='tiba', book='sgj', vol='别集卷11', title='題東坡大字', genre='題跋'),
    dict(id='htj-shuishi', g='tiba', book='sgj', vol='别集卷11', title='題東坡水石', genre='題跋'),
    dict(id='htj-zhushi', g='tiba', book='sgj', vol='别集卷11', title='題東坡竹石', genre='題跋'),
    dict(id='htj-zishu', g='tiba', book='sgj', vol='别集卷12', title='䟦東坡自書所賦詩', genre='題跋'),
    dict(id='htj-changduan', g='tiba', book='sgj', vol='别集卷12', title='䟦東坡長短句', genre='題跋'),
    dict(id='htj-zicao', g='tiba', book='sgj', vol='别集卷12', title='䟦自草東坡詩', genre='題跋'),
    dict(id='htj-zhouyan', g='tiba', book='sgj', vol='别集卷12', title='書王周彦東坡帖', genre='題跋'),
    dict(id='cbz-hua', g='tiba', book='jlj', vol='卷33', title='跋翰林東坡公畫', genre='題跋'),
    dict(id='cbz-yique', g='tiba', book='jlj', vol='卷33', title='跋東坡所記漳守柯述異鵲事後', genre='題跋'),
    dict(id='lzy-dushi', g='tiba', book='gxq', vol='卷38', title='跋東坡帖', genre='題跋'),
    dict(id='lzy-duxin', g='tiba', book='gxq', vol='卷38', title='跋東坡書多心經', genre='題跋'),
    dict(id='lzy-yupan', g='tiba', book='gxq', vol='卷38', title='跋東坡玉盤盂詩後', genre='題跋'),
    dict(id='lzy-guanyin', g='tiba', book='gxq', vol='卷38', title='跋東坡觀音賛', genre='題跋'),
    dict(id='lzy-dayu', g='tiba', book='gxq', vol='卷38', title='跋東坡大庾嶺所寄詩', genre='題跋'),
    dict(id='lzy-duzs', g='tiba', book='gxq', vol='卷38', title='又跋東坡與杜子師書', genre='題跋'),
    dict(id='lzy-lanting', g='tiba', book='gxq', vol='卷38', title='又跋東坡蘭亭園記', genre='題跋'),
    dict(id='lzy-langao', g='tiba', book='gxq', vol='卷38', title='為楊元發跋東坡所書蘭皋亭記', genre='題跋'),
    dict(id='lzy-yuanjue', g='tiba', book='gxq', vol='卷38', title='跋東坡先生書圓覺經十一偈後', genre='題跋'),
    dict(id='lzy-sishi', g='tiba', book='gxq', vol='卷38', title='跋東坡四詩', genre='題跋'),
    dict(id='lzy-guiqu', g='tiba', book='gxh', vol='卷15', title='跋東坡諸公追和淵眀歸去來引後', genre='題跋'),
    dict(id='zl-shujuan', g='tiba', book='ksj', vol='卷45', title='東坡書巻', genre='題跋'),
]

# 短評：(作者, 說明, 引文, 來源鍵)；引文逐字核對
REMARK_SRC = {
    'songshi444': ('《宋史》卷四百四十四〈文苑傳六〉', '宋史/卷444', '宋史__卷444.txt'),
    'songshi338': ('《宋史》卷三百三十八〈蘇軾傳〉', '宋史/卷338', '宋史__卷338.txt'),
    'lcyy': ('蘇籀《欒城遺言》（四庫全書本）', '欒城遺言 (四庫全書本)', '欒城遺言 (四庫全書本).txt'),
}
# 短評：引文由腳本自所據頁面截取（from 起、to 止，皆含），不手打
REMARKS = [
    dict(who='李廌', what='蘇軾卒，李廌哭之，作文以祭。祭文全文今不傳，《宋史》錄其中兩句。', src='songshi444',
         frm='軾亡，廌哭之慟', to='讀者為悚。', year=1101),
    dict(who='張耒', what='張耒在潁州聞蘇軾訃，為之舉哀行服，因此被貶。', src='songshi444',
         frm='初，耒在潁，聞蘇軾訃', to='安置于黃。', year=1101),
    dict(who='陳師道', what='陳師道受蘇軾賞識，卻自言師承曾鞏。', src='songshi444',
         frm='官潁時，蘇軾知州事', to='其自守如是。', year=1091),
    dict(who='蘇轍', what='蘇轍孫蘇籀記蘇轍評兄弟之文。蘇籀生於 1091 年，所記為蘇轍晚年語。', src='lcyy',
         frm='公曰子瞻之文', to='予文但穩耳'),
    dict(who='宋神宗', what='《宋史》本傳記宣仁太后轉述神宗讀蘇軾文章時的稱歎，時在元祐初蘇軾任翰林學士。', src='songshi338',
         frm='軾嘗鎖宿禁中', to='左右皆感涕。', year=1086),
]

ERA_EXTRA = {'崇寧': 1102, '大觀': 1107, '政和': 1111, '宣和': 1119, '靖康': 1126, '建炎': 1127, '紹興': 1131}
NUM = {'元': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}


def page_file(title):
    return os.path.join(RAW, title.replace('/', '__') + '.txt')


def needed_titles():
    ts = set()
    for p in PIECES:
        ts.add(BOOKS[p['book']][2] + p['vol'])
        if p.get('punct'):
            ts.add(p['punct'][0])
    for v in REMARK_SRC.values():
        ts.add(v[1])
    return ts


def fetch():
    """自資料庫轉儲取頁（同 fetch_dump_pages.py）：先查索引得各頁所在壓縮流，再以 HTTP Range 只取這些流。"""
    os.makedirs(RAW, exist_ok=True)
    if not os.path.exists(IDX):
        os.makedirs(os.path.dirname(IDX), exist_ok=True)
        req = urllib.request.Request(DUMP.replace('.xml.bz2', '-index.txt.bz2'), headers={'User-Agent': UA})
        open(IDX, 'wb').write(urllib.request.urlopen(req, timeout=600).read())
    want, found, offs, last = needed_titles(), {}, [], None
    with bz2.open(IDX, 'rt', encoding='utf-8') as f:
        for line in f:
            off, _, t = line.rstrip('\n').split(':', 2)
            off = int(off)
            if off != last:
                offs.append(off)
                last = off
            if t in want:
                found[t] = off
    nxt = {o: offs[k + 1] for k, o in enumerate(offs[:-1])}
    for s in sorted(set(found.values())):
        req = urllib.request.Request(DUMP, headers={'User-Agent': UA, 'Range': 'bytes=%d-%d' % (s, nxt[s] - 1)})
        xml = bz2.decompress(urllib.request.urlopen(req, timeout=300).read()).decode('utf-8')
        for pg in ET.fromstring('<r>' + xml + '</r>').iter('page'):
            t = pg.findtext('title')
            if t in want:
                open(page_file(t), 'w', encoding='utf-8').write(pg.find('revision').findtext('text') or '')
    miss = want - set(found)
    if miss:
        sys.exit('轉儲中找不到：' + '、'.join(sorted(miss)))


_SK = None


def skchars():
    global _SK
    if _SK is None:
        _SK = {}
        f = os.path.join(ROOT, 'raw', 'skchar', 'Module_SKchar.txt')
        for k, v in re.findall(r"\['(\d+)'\]=\{([^}]*)\}", open(f, encoding='utf8').read()):
            m = re.match(r'\s*"([^"]+)"', v)
            if m:
                _SK[k] = m.group(1)
    return _SK


def clean(line):
    line = re.sub(r'\{\{SKchar\|(\d+)\}\}', lambda m: skchars().get(m.group(1), m.group(0)), line)
    line = re.sub(r'\{\{SKchar\|[^}]*\}\}', '□', line)
    line = re.sub(r'\{\{YL\|([^}|]*)\}\}', r'\1', line)
    line = re.sub(r'\{\{SK notes\|([^{}]*)\}\}', lambda m: '（' + m.group(1) + '）', line)
    line = re.sub(r'\{\{SK anchor\|([^{}]*)\}\}', r'\1', line)
    line = re.sub(r'\{\{[^{}]*\}\}', '', line)
    line = re.sub(r'<[^>]+>', '', line)
    line = re.sub(r'cq=\d+', '', line)  # 四庫本頁碼標記
    return line.replace('　', '').replace('﻿', '').strip()


def era_years(raw):
    """原文 {{YL|…}} 紀年 → 公元年。"""
    ys = []
    eras = era_table()
    for e in re.findall(r'\{\{YL\|([^}|]*)\}\}', raw):
        m = re.match(r'(.+?)([元一二三四五六七八九十]+)年', e)
        if not m:
            continue
        name, n = m.group(1), m.group(2)
        k = NUM[n[0]] if len(n) == 1 else (10 + (NUM[n[1]] if len(n) > 1 else 0) if n[0] == '十' else NUM[n[0]] * 10 + (NUM[n[2]] if len(n) > 2 else 0))
        if name in eras:
            ys.append(eras[name] + k - 1)
    return ys


_ERA = None


def era_table():
    global _ERA
    if _ERA is None:
        _ERA = dict(ERA_EXTRA)
        for t in json.load(open(os.path.join(ROOT, 'data', 'timeline.json'), encoding='utf-8')):
            m = re.match(r'(.+?)元年', t['era'] or '')
            if m:
                _ERA.setdefault(m.group(1), t['year'])
    return _ERA


def extract(p):
    s = open(page_file(BOOKS[p['book']][2] + p['vol']), encoding='utf-8').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    m = re.search(r'<poem>(.*?)</poem>', s, re.S)
    lines = [l for l in (m.group(1) if m else s).split('\n') if l.strip()]
    def is_title(l):
        if p.get('start'):
            return p['start'] in l
        l = re.sub(r'\{\{YL\|([^}|]*)\}\}', r'\1', l)
        return clean(re.sub(r'\{\{SK notes\|[^{}]*\}\}', '', l)) == p['title']
    others = {q['title'] for q in PIECES if q['book'] == p['book'] and q['vol'] == p['vol'] and q is not p}
    # 卷首目錄在「宋　某某　撰」行之前，跳過
    first = next((i for i, l in enumerate(lines) if re.search(r'宋\s*　*\S{2,4}\s*　*撰', l)), 0)
    head = body = None
    for i, l in enumerate(lines):
        if i < first or not is_title(l):
            continue
        start = i - 1 if p.get('start') else i
        body = []
        for x in lines[start + 1:]:
            if p.get('split') and x.rstrip().endswith(p['split']):  # 下一篇篇題連在本行末
                body.append(x.split(p['split'])[0])
                break
            if 'SK anchor' in x or clean(x) in others or (p.get('end') and clean(x) == p['end']) or re.search(r'[巻卷][一二三四五六七八九十百]+\s*$', clean(x)):
                break
            body.append(x)
        if body:
            head = lines[start]
            break
    if not body:
        sys.exit('找不到篇題或篇無正文：%s %s' % (p['vol'], p['title']))
    m = re.search(r'\{\{SK notes\|([^{}]*)\}\}', re.sub(r'\{\{YL\|([^}|]*)\}\}', r'\1', head))
    sub = clean('{{SK notes|' + m.group(1) + '}}') if m and not p.get('start') else None
    return [clean(l) for l in body], sub, era_years('\n'.join([head] + body))


def punctuate(paras, punct_title):
    import build_punct_wen as bp
    from build_punct_wen import clean_wiki, seg_inserts
    src = clean_wiki(open(page_file(punct_title), encoding='utf-8').read())
    src = re.sub(r'\{\{[^{}]*\}\}', '', src)
    # 分段也照有標點本：其段落分隔記作「¶」，當作標點一併移入
    src = re.sub(r'\s*\n\s*\n\s*', '¶', src.strip())
    bp.PUN.add('¶')
    text = '\n'.join(paras)
    ins, ratio, covered = seg_inserts(text, src)
    out = ''.join(c + ins.get(i, '') for i, c in enumerate(text))
    out = re.sub(r'¶+', '\n', out.replace('\n', '¶'))
    return [x for x in out.split('\n') if x], ratio, seg_inserts.last_diffs


def site_punct():
    """scripts/shiren_punct.txt：本站所加標點。去掉標點與分段後須與四庫本原文逐字相同。"""
    out, cur = {}, None
    for line in open(os.path.join(ROOT, 'scripts', 'shiren_punct.txt'), encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('# '):
            continue
        if line.startswith('## '):
            cur = line[3:].strip()
            out[cur] = []
        else:
            out[cur].append(line)
    return out


SITE_PUN = set('，。、；：？！「」『』〈〉《》')


PUNCT = re.compile(r'[\s，。、；：？！「」『』《》〈〉（）()—…·]')


def main():
    if '--fetch' in sys.argv:
        fetch()
    tl = {t['year'] for t in json.load(open(os.path.join(ROOT, 'data', 'timeline.json'), encoding='utf-8'))}
    pieces = []
    for p in PIECES:
        paras, sub, ys = extract(p)
        bname, author, prefix = BOOKS[p['book']]
        vol = p['vol']
        rec = dict(id=p['id'], group=p['g'], author=author, title=p.get('label') or p['title'], genre=p['genre'],
                   subtitle=sub, text=paras, text_punct=None, punct=None, jiaoji=[],
                   source=dict(book=bname, vol=vol.replace('别集', '別集'), edition=EDITION,
                               url=WS + urllib.parse.quote(prefix + vol)),
                   date=None, years=[], note=p.get('note'), links=p.get('links', []))
        if p.get('date'):
            rec['date'] = dict(year=p['date'][0], basis=p['date'][1], in_timeline=p['date'][0] in tl)
        yrs = sorted(set(ys + ([p['date'][0]] if p.get('date') else [])))
        rec['years'] = [dict(year=y, in_timeline=y in tl) for y in yrs]
        if p.get('punct'):
            tp, ratio, diffs = punctuate(paras, p['punct'][0])
            if ratio < 0.85:
                sys.exit('標點來源對不上：%s %.2f' % (p['title'], ratio))
            rec['text_punct'] = tp
            rec['punct'] = dict(source=p['punct'][1], url=WS + urllib.parse.quote(p['punct'][0]), ratio=round(ratio, 3))
            rec['jiaoji'] = [dict(context=d['context'], base=d['siku'], other=d['other'], src=p['punct'][1]) for d in diffs]
        pieces.append(rec)
    sp, bad = site_punct(), 0
    for rec in pieces:
        if rec['text_punct'] or rec['id'] not in sp:
            continue
        mine = sp[rec['id']]
        plain = ''.join(c for c in ''.join(mine) if c not in SITE_PUN)
        orig = ''.join(rec['text'])
        if plain != orig:
            k = next((i for i, (a, b) in enumerate(zip(plain, orig)) if a != b), min(len(plain), len(orig)))
            print('標點本與原文不合：', rec['id'], '本站…' + plain[max(0, k - 8):k + 8], '原文…' + orig[max(0, k - 8):k + 8])
            bad += 1
            continue
        rec['text_punct'] = mine
        rec['punct'] = dict(source='本站', url=None, ratio=1)
    if bad:
        sys.exit('有 %d 篇標點本與原文不合，未寫出' % bad)
    remarks = []
    for r in REMARKS:
        name, title, f = REMARK_SRC[r['src']]
        raw = open(os.path.join(RAW, f), encoding='utf-8').read()
        raw = re.sub(r'\{\{YL\|([^}|]*)\}\}', r'\1', raw)
        i = raw.find(r['frm'])
        j = raw.find(r['to'], i)
        if i < 0 or j < 0 or j - i > 600:
            bad += 1
            print('截取不到：', r['who'], r['frm'])
            continue
        text = clean(raw[i:j + len(r['to'])])
        remarks.append(dict(who=r['who'], what=r['what'], text=text,
                            src=dict(name=name, url=WS + urllib.parse.quote(title)),
                            year=r.get('year'), in_timeline=r.get('year') in tl))
    if bad:
        sys.exit('有 %d 條短評核對不到，未寫出' % bad)
    authors = {a: v for a, v in AUTHORS.items() if any(x['author'] == a for x in pieces) or any(x['who'] == a for x in remarks)}
    out = dict(generated='2026-12-14', groups=[dict(id=g, title=t) for g, t in GROUPS], authors=authors,
               pieces=pieces, remarks=remarks)
    json.dump(out, open(os.path.join(ROOT, 'data', 'shiren.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(pieces), '篇，', len(remarks), '條短評；有標點', sum(1 for x in pieces if x['text_punct']), '篇')


if __name__ == '__main__':
    main()
