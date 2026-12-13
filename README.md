# 吟嘯且徐行

蘇軾（蘇東坡，1037–1101）作品全集與年表網站。目標是收錄他存世的全部作品，並把每篇作品掛在一份詳細、可瀏覽的年表上，按年份、地點、人物、事件互相關聯。網站全部使用繁體字。

## 目前進度（第一版：東坡詞 + 年表骨架）

- 東坡詞 362 首（含殘篇 16 首），由腳本自 chinese-poetry 導入，與 Werneror/Poetry 逐字比對，得異文 313 條（`reports/ci_variants.csv`）；2026-12-13 主人審定全部從校本，已寫入定本；簡繁字形初步核查無誤；正文後附校記（「《全宋詞》作……，此處從校本」）
- 逐首繫年：以朱祖謀《東坡樂府》編年本（彊村叢書本，Project Gutenberg #24028，公有領域）為依據，已繫年 204 首，其中存疑 23 首；朱本卷三不編年者 129 首暫不繫年
- 年表 1037–1101 逐年骨架：年號、干支、虛歲、地點、官職、事件（事件為 AI 初稿，待與孔凡禮《蘇軾年譜》逐條核對）
- 主要地點 16 處（宋代地名／今地名／座標／居留時段），人物 12 位（基本資料）
- 頁面：首頁、詞作列表（搜尋、詞牌篩選）、單篇頁（可切換底本原字形）、年表、逐年頁、異文表、凡例

## 原則

1. **原文零生成**：所有原文經腳本自數據源導入，不由 AI 手打、補字或修正。疑誤只標記。
2. **雙源校對**：與第二來源逐字比對，異文逐條記錄，交主人判斷，不自動取捨。
3. **來源可追溯**：每篇作品記錄數據集、檔案、條目；每條繫年記錄依據。
4. **存疑從寬**：有爭議者標注存疑。

## 數據來源

| 來源 | 版本 | 許可 | 用途 |
| --- | --- | --- | --- |
| [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) `宋词/ci.song.*.json`（author = 苏轼） | commit `b8594f8` | MIT | 詞的底本 |
| [朱祖謀《東坡樂府》編年本](https://www.gutenberg.org/ebooks/24028) | Gutenberg #24028 | 公有領域 | 繫年依據 |
| [Werneror/Poetry](https://github.com/Werneror/Poetry) `宋_*.csv`（作者 = 苏轼） | commit `4cfe49c` | MIT | 第二來源；小序取自其「題目」欄 |

兩個來源皆為簡體。繁體由 OpenCC `s2tw`（臺灣通行字形，不轉換詞彙）機械轉換，並以上下文規則處理「云／雲」「余／餘」「里／裡」等一字多形；原字形保存在 `text_original`，含一對多字的位置列於 `reports/ci_glyph_review.csv` 供覆核。

## 網站圖標

`favicon.svg` 的「蘇」字為蘇軾手書，取自〈祭黃幾道文〉卷（元祐二年，1087）中「蘇軾」之「蘇」，圖源 [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:%E8%8B%8F%E8%BD%BC_%E6%A5%B7%E4%B9%A6%E7%A5%AD%E9%BB%84%E5%B9%BE%E9%81%93%E6%96%87%E5%8D%B7.jpg)（公有領域），以 potrace 描摹為向量。

## 目錄

```
index.html  style.css  favicon.svg  js/app.js   靜態網站（GitHub Pages）
data/ci.json         詞作
data/timeline.json   年表
data/places.json     地點
data/people.json     人物
reports/             異文表、字形覆核表（CSV，可填 decision / ok 欄）
scripts/             導入與生成腳本
raw/                 原始數據（不入庫）
```

## 重新生成數據

```bash
pip install opencc
./scripts/fetch_sources.sh
python3 scripts/build_ci.py
python3 scripts/build_dating.py
python3 scripts/build_timeline.py
```

作品編號（如 `ci-0001`）按底本順序分配，上線後不再更改。
