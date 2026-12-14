# 一樽江月

蘇軾（蘇東坡，1037–1101）作品全集與年表網站。收錄他存世的詩、詞、文，並把每篇作品掛在一份逐條核查的年表上，按年份、地點、人物互相關聯。網站全部使用繁體字。網址：https://mrwengkb.github.io/SuDongpo/

## 現況（2026-12-14）

| 部分 | 數量 | 底本 | 校記 | 繫年 |
| --- | --- | --- | --- | --- |
| 詞 | 369 首 | 朱本《東坡樂府》333、補遺 22、《全宋詞》14 | 596 條（246 首） | 209 首 |
| 詩 | 2,825 首 | 四庫本《東坡全集》2,519、補遺 160、《全宋詩》146（其中存目 89） | 3,309 條 | 419 首 |
| 文 | 3,606 篇 | 四庫本《東坡全集》2,583、補遺 1,023 | 6,168 條 | 465 篇 |

- **底本次序**（主人 2026-12-13 定）：朱祖謀《東坡樂府》→ 四庫本《東坡全集》→ 維基文庫《東坡全集》補遺 →《全宋詞》→《全宋詩》。每篇作品都有所本，五者皆無者 0 篇（`reports/底本統計.md`）。
- **校記**：正文照錄底本；他本文字不同處於篇末出校記，一律作「《某集》又作……」，同字異體不出校。Markdown 版見 `reports/` 下的異文檔（由 `scripts/export_jiaoji_md.py` 生成）。舊的「異文表」頁已撤下。
- **標點**：詩的標點據《全宋詩》對齊移入四庫本；詞以《全宋詞》標點對齊移入朱本，缺者據同詞牌同字數之詞補；文據維基文庫有標點本逐字對齊（2,415 篇有標點）；補遺照錄原頁標點。
- **年表**：1037–1101 逐年，事件 115 條：原有 98 條全部「已核」，另據李常生《蘇軾行蹤考》補 17 條（其中 11 條書中引有原文、已核，6 條為作者推定）：以《宋史》本傳與本紀、李燾《續資治通鑑長編》、王宗稷《東坡先生年譜》、蘇軾本人表狀詩文的紀年與署銜為據，維基百科（繁體版）及網友年譜、學位論文、蘇東坡網〈苏轼生卒年表〉等二手資料只作參照，不合原典者列為另說。AI 問答所提線索只作查找方向，以原典覆核後才採用。年表總表只列事件；點入年份可見該年已繫年的詞、詩、文及繫年依據，並附王譜原文與史料摘句。
- **行跡與人物**：地點 16 處、人物 12 位，簡介引維基百科（繁體版）。

## 龍箋參證繫年（2026-12-14）

- 據龍榆生《東坡樂府箋》（朱孝臧編年，上海古籍出版社 2017 年簡體版，頁碼據此本；臺北華正書局 1985 年繁體本卷次相同）參證詞的繫年，`scripts/apply_longjian.py` 讀 `scripts/longjian_dating.json` 寫入 `data/ci.json`，每首注明龍箋卷次、頁碼（欄位 `longjian`）。
- 龍箋全書重新文字識別，以首句定位每首詞，取所在年份標題為龍箋編年；分歧處逐條核對頁面。只錄年份、頁碼與龍氏編年理由的轉述，不錄箋注（主人 2026-12-14 定：龍箋只作繫年與存疑處的參考）。
- 結果：與本站繫年相同 193 首；本站原據朱本編次推定或案語數說者改從龍箋 10 首；朱本案語明載而龍箋不同者 2 首，不改，龍箋列另說；新繫年 4 首（〈西江月〉點點樓頭細雨、〈瑤池燕〉、〈如夢令〉二首）。

## 書畫目錄（2026-12-14）

- `data/shuhua.json`（`scripts/build_shuhua.py` 生成）：存世墨跡 67 條（臺北故宮 41、北京故宮 10、其他公私收藏 16）、畫 5 條、刻帖碑刻、卞永譽《式古堂書畫彙考》書卷十蘇軾篇題 56 條及今存對應
- 每條注明所據（館藏頁面、學術文章、報導），真偽與年代異說照錄出處；款署紀年或館方考訂年份者 19 件連到年表
- 每件有獨立頁面 `#/shuhua/<id>`：圖版在上，圖源與授權在圖下，館藏頁與所據連結在最後
- 圖版 27 件（`img/shuhua/`，`scripts/shuhua_images.py` 列出每張的 Commons 檔名與授權）：只用 Wikimedia Commons 上標為公有領域或 CC0 的檔案，多為國立故宮博物院 Open Data、故宮博物院（北京）數字文物庫的副本；長卷高 560px，其餘最長邊 1600px；故宮 Open Data PDF 頁已裁去拍攝色卡。找不到明確可自由使用圖檔者不存圖，只連館藏頁

## 網站標題集字

站名「一樽江月」（語出〈念奴嬌·赤壁懷古〉「一尊還酹江月」）。`img/title-jizi.png`（@2x 另檔）四字集自臺北故宮蘇軾墨跡（Open Data PDF 經 Commons）：一（〈前赤壁賦〉故書000068「以一瞬」）、樽（〈中山松醪賦〉中書000045「紋樽」；〈前赤壁賦〉原文作罇，故不取）、江（〈前赤壁賦〉「江上之清風」）、月（〈前赤壁賦〉「山間之明月」）；避開〈前赤壁賦〉卷首文徵明補書三十六字。去底色、統一墨色。凡例亦有說明；舊標題「吟嘯且徐行」的集字出處留在凡例。

## 意象與主題（2026-12-14）

- **篇題修正**（2026-12-14）：四庫本導入時有 25 首詩的篇題誤連小序、他人原唱或相鄰作品的題目正文（如〈中秋見月和子由〉前連蘇轍原唱全詩），由 `scripts/fix_shi_titles.py` 拆開：小序移作小序，他篇文字移出並在頁面注明，原篇題保存在 `title_raw`。其中〈題潭州徐氏春暉亭〉〈書辨才白雲堂壁〉篇題處連有另外四首詩（〈次韻參寥寄少游〉〈謝曹子方惠新茶〉〈書深密伽陀〉〈過土山寨〉），經查《全宋詩》皆列為蘇軾「存目」，全文分屬釋元淨（辯才）、劉攽、黃庭堅，故不收為蘇作，只在頁面注明。
- **意象**（`data/yixiang.json`、`data/yixiang/<意象>.json`，`scripts/build_yixiang.py` 生成）：統計本站詩、詞正文中名物出現的次數，與 chinese-poetry《全宋詩》《全宋詞》（除去蘇軾）比較（Dunning 對數似然比 G²），異體字合併計數。甲、常見意象（≥150 次）30 個；乙、特色意象（≥30 次且明顯多用，G² ≥ 15.13）16 個；丙、專名 5 個；丁、編者所選 2 個（菊、鴻）。甲組剔除玉、金、門、書、城、田、衣（多作修飾語或泛稱），不收時令詞，「白髮」併入「髮」，不做年份分布（主人 2026-12-14 定）。哪些字算名物是編者判斷，全部候選見 `reports/意象候選統計.csv`。每個意象一頁，列出詩、詞、賦全部用例並連到作品；表時間的「正月」等按規則排除，排除的例句列於頁末。
- **自動更新**：詞、詩、文正文（`data/ci.json` 等）一有改動，GitHub Actions（`.github/workflows/yixiang.yml`）就重跑 `scripts/build_yixiang.py` 並提交，意象頁的用例和次數隨之更新。基線數字存在 `scripts/yixiang_baseline.json`，有 `raw/chinese-poetry` 時本機重跑會刷新它。標點本夾注的「（一作某）」不算正文。
- **主題**（`data/zhuti.json`，`scripts/build_zhuti.py` 生成）：本站不自行歸納，只彙集古人評論（《宋史》本傳、《人間詞話》、《滄浪詩話》、《碧雞漫志》、《後山詩話》、胡寅〈酒邊詞序〉、蘇轍〈子瞻和陶淵明詩集引〉）與蘇軾自述的原文，10 個主題 29 條引文，腳本逐字核對所據文本。現代學者論述待讀到原書後補。

## 時人（2026-12-14）

`data/shiren.json`（`scripts/build_shiren.py` 生成）：蘇軾同時人紀念、評價他的文字 77 篇，另有短評 5 條。「時人」指與蘇軾同時、與他有交往的人（親屬、師長、門人、同僚）；宋孝宗贊、《宋史》本傳等後世之作不收，唱和詩與一般往來書信不收。

- 一、墓誌、祭文、挽詞：蘇轍〈亡兄子瞻端明墓誌銘〉〈祭亡兄端明文〉〈再祭亡兄端明文〉、晁補之〈祭端明蘇公文〉、李之儀〈東坡挽詞〉
- 二、像贊：黃庭堅、晁補之、李之儀、鄒浩
- 三、書信、序引、薦狀：歐陽修〈與梅聖俞〉（嘉祐二年）〈舉蘇軾應制科狀〉、秦觀〈荅傅彬老簡〉、畢仲游〈上蘇子瞻學士書〉、黃庭堅〈上蘇子瞻書二首〉、蘇轍〈子瞻和陶淵明詩集引〉〈題東坡遺墨巻後〉
- 四、題跋、賦：黃庭堅 45 篇、李之儀 11 篇、晁補之 2 篇、張耒 1 篇
- 短評：《宋史》卷四百四十四所記李廌祭文句、張耒舉哀、陳師道，《宋史》本傳所記神宗語，《欒城遺言》所記蘇轍語

全文取維基文庫四庫全書本各集（資料庫轉儲），腳本按篇題行截取，不手打、不改字。維基文庫另有有標點本者（墓誌銘、〈和陶引〉）按字對齊移入標點與分段，兩本異文出校記。其餘 75 篇網上未見可據的標點本（維基文庫、殆知閣所收皆四庫本系統無標點文字；ctext 禁止抓取），由本站加標點、分段，存 `scripts/shiren_punct.txt`，腳本去掉標點後與四庫本逐字比對，一字不合即報錯。頁面可切換回四庫原式。李廌、張耒的祭蘇軾文，維基文庫所收各本未見全文。

## 原則

1. **原文零生成**：所有原文經腳本自數據源導入，不由 AI 手打、補字或修正。疑誤只標記。
2. **定底本、出校記**：按上述底本次序取底本，他本異文逐條記錄為校記，不改底本。
3. **來源可追溯**：每篇作品記錄底本與他本的出處；每條繫年、每條年表事件記錄依據。
4. **存疑從寬**：有爭議者標注存疑，另說並列。
5. **版權**：現代注本與孔凡禮等今人著作不抄錄、不憑記憶重構。

## 字形

詩、文、詞照錄底本字形（四庫本、朱本、補遺原頁，含舊字形、異體），不經簡繁轉換。四庫本以 SKchar 模板標示的罕用字，依維基文庫 Module:SKchar 對照表還原為本字，無本字者作「□」。

只有以下兩處用到轉換：
- 《全宋詞》數據（chinese-poetry 宋詞）為簡體。朱本、補遺皆未收而以《全宋詞》為底本的 14 首詞，以及詞頁「全宋詞本」的對照文字，以 OpenCC `s2tw` 轉為繁體並經上下文規則校正；原簡體字保存在數據中，頁面可切換查看。
- 年表摘句與人物簡介取維基百科繁體版（zh-tw），即維基百科自身繁簡轉換系統所呈現的文字（轉換表由編者維護），非本站轉換。

正文只換「曰」一字的字型為 Shippori Mincho，以免與「日」混淆；其餘用 Noto Serif TC。

## 數據來源

| 來源 | 許可 | 用途 |
| --- | --- | --- |
| [維基文庫《東坡全集》四庫全書本](https://zh.wikisource.org/wiki/東坡全集_(四庫全書本)) 及其有標點本、補遺 | 公有領域 | 詩、文底本；補遺；文的標點 |
| [朱祖謀《東坡樂府》編年本](https://www.gutenberg.org/ebooks/24028)（Gutenberg #24028） | 公有領域 | 詞底本與繫年 |
| [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)「宋词」「全唐诗」下宋詩 | MIT | 《全宋詞》《全宋詩》：底本次序末二位、校本、標點 |
| [Werneror/Poetry](https://github.com/Werneror/Poetry)「宋」 | MIT | 校本 |
| 維基文庫《宋史》本傳、本紀，《續資治通鑑長編》（四庫全書本） | 公有領域 | 年表核查 |
| 維基百科（繁體版） | CC BY-SA 4.0 | 年表摘句、人物簡介、今地座標 |
| Natural Earth 1:50m | 公有領域 | 行跡地圖底圖 |

維基文庫頁面經 Wikimedia 資料庫轉儲（dump）取得，避免 API 限流。

## 網站圖標

`favicon.svg` 的「蘇」字為蘇軾手書，取自〈祭黃幾道文〉卷（元祐二年，1087，上海博物館藏）中「蘇軾」之「蘇」，圖源 [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:%E8%8B%8F%E8%BD%BC_%E6%A5%B7%E4%B9%A6%E7%A5%AD%E9%BB%84%E5%B9%BE%E9%81%93%E6%96%87%E5%8D%B7.jpg)（公有領域），以 potrace 描摹為向量。

## 目錄

```
index.html  style.css  favicon.svg  js/app.js  sw.js   靜態網站（GitHub Pages，可安裝至手機）
data/ci.json shi.json wen.json   詞、詩、文
data/timeline.json   年表
data/places.json people.json basemap.json   地點、人物、地圖
data/shuhua.json     書畫目錄
reports/             校記 Markdown、底本統計、比對報告
scripts/             導入與生成腳本
raw/                 原始數據（不入庫）
```

## 重新生成數據

```bash
pip install opencc
./scripts/fetch_sources.sh
python3 scripts/fetch_dongpo_quanji.py     # 維基文庫《東坡全集》115 卷
python3 scripts/fetch_dpqj_punct.py        # 有標點本目錄
python3 scripts/fetch_dump_pages.py        # 自 dump 取有標點本與補遺各頁
python3 scripts/fetch_wiki_tw.py           # 維基百科繁體版（限流，可能需重跑）

python3 scripts/build_ci.py
python3 scripts/build_dating.py
python3 scripts/build_shi.py
python3 scripts/build_shi_siku.py
python3 scripts/build_wen.py
python3 scripts/build_timeline.py
python3 scripts/build_timeline_refs.py
python3 scripts/build_wang_nianpu.py
python3 scripts/build_map_people.py
python3 scripts/apply_wiki_tw.py
python3 scripts/build_dating_shiwen.py
python3 scripts/build_punct_wen.py
python3 scripts/build_buyi.py
python3 scripts/compare_ci_buyi.py
python3 scripts/build_ci_zhu.py
python3 scripts/punct_by_cipai.py
python3 scripts/build_shi_buyi_base.py
python3 scripts/finalize_jiaoji.py
python3 scripts/build_shuhua.py            # 書畫目錄（館藏資料為人工整理，見腳本內注）
python3 scripts/export_base_report.py      # reports/底本統計.md
python3 scripts/export_jiaoji_md.py        # reports/異文_*.md
```

作品編號（如 `ci-0001`、`shi-b0123`）按底本順序分配，上線後不再更改。
