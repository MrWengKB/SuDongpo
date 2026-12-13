"""同字異體判斷（詩、文校記共用）：不同處若只是同字異體，不列校記。"""
import os, unicodedata
from build_punct_wen import nchar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_variants():
    """異體字對：cjkvi-variants（漢語大字典異體字表、第一批異體字整理表等，raw/cjkvi/，取自 github.com/cjkvi/cjkvi-variants）。
    兩字都是 Big5 常用字、簡化後又不同的（如 巖/嚴），多半是不同的字，不當異體。另加四庫本抄寫常見的 巳/己/已、茍/苟、鴈/雁、踈/疏、戸/戶、缾/瓶。"""
    pairs = set()
    for f in os.listdir(os.path.join(ROOT, 'raw', 'cjkvi')):
        for line in open(os.path.join(ROOT, 'raw', 'cjkvi', f), encoding='utf8'):
            if line.startswith('#') or line.count(',') < 2:
                continue
            a, rel, b = line.strip().split(',', 2)
            if len(a) != 1 or len(b) != 1 or '<' in b:
                continue
            if 'variant' not in rel and 'old' not in rel:
                continue
            def big5(c):
                try:
                    c.encode('big5'); return True
                except UnicodeEncodeError:
                    return False
            if big5(a) and big5(b) and nchar(a) != nchar(b):
                continue
            pairs.add((a, b)); pairs.add((b, a))
    # 舊字形（康熙字典體，朱本等舊刻常見）與今通行字形
    OLD = '淸清 靑青 飮飲 尙尚 鄕鄉 郞郎 敎教 竝並 幷并 眞真 卽即 旣既 衆眾 羣群 爲為 僞偽 寍寧 甯寧 綫線 閒間 囘回 迴回 呑吞 産產 說説 爭争 黃黄 硏研 姸妍 㝡最 敍敘 敘叙 蔕蒂 歎嘆 晉晋 綠緑 錄録 黑黒 溫温 蘂蕊 蕋蕊 牀床 醖醞 淚泪 兎兔 冦寇 觧解 槩概 恠怪'
    for pr in OLD.split():
        pairs |= {(pr[0], pr[1]), (pr[1], pr[0])}
    for a, b in ('巳已', '己已', '己巳', '茍苟', '鴈雁', '踈疏', '戸戶', '缾瓶'):
        pairs |= {(a, b), (b, a)}
    return pairs


VARS = None


def same(a, b):
    """兩段字是否只是同字異體。"""
    global VARS
    if VARS is None:
        VARS = load_variants()
    return len(a) == len(b) and all(x == y or nchar(x) == nchar(y) or (x, y) in VARS or rare_form(x, y) for x, y in zip(a, b))


def big5(c):
    try:
        c.encode('big5'); return True
    except UnicodeEncodeError:
        return False


def rare_form(x, y):
    """四庫本用了 Big5 以外的罕用字形（多為異體、避諱缺筆字，如 㸔、𤣥），他本作通行字：視為同字異寫。缺字「□」不在此列。"""
    if x == '□' or y == '□':
        return False
    if unicodedata.normalize('NFKC', x) == unicodedata.normalize('NFKC', y):
        return True
    return not big5(x) and big5(y)


