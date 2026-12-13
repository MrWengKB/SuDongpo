#!/usr/bin/env bash
# 下載原始數據到 raw/（不上線）。
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p raw && cd raw
if [ ! -d chinese-poetry ]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/chinese-poetry/chinese-poetry.git
  (cd chinese-poetry && git sparse-checkout set 宋词)
fi
if [ ! -d Werneror-Poetry ]; then
  git clone --depth 1 --filter=blob:none --no-checkout https://github.com/Werneror/Poetry.git Werneror-Poetry
  (cd Werneror-Poetry && git checkout HEAD -- 宋_1.csv 宋_2.csv 宋_3.csv 宋_4.csv LICENSE README.md)
fi
(cd chinese-poetry && echo "chinese-poetry $(git rev-parse HEAD)") > versions.txt
(cd Werneror-Poetry && echo "Werneror/Poetry $(git rev-parse HEAD)") >> versions.txt
cat versions.txt
# 朱祖謀《東坡樂府》編年本（彊村叢書，公有領域），Project Gutenberg #24028
[ -f gutenberg-24028.txt ] || curl -sL -o gutenberg-24028.txt https://www.gutenberg.org/cache/epub/24028/pg24028.txt
echo "Gutenberg #24028 $(sha1sum gutenberg-24028.txt | cut -c1-12)" >> versions.txt
# 宋詩（全唐诗 目錄下 poet.song.*.json）
(cd chinese-poetry && git sparse-checkout add 全唐诗)
# 年表史料：《宋史》卷338、維基百科〈蘇軾〉
mkdir -p bio
UA="SuDongpoSiteBuilder/1.0 (https://github.com/MrWengKB/SuDongpo)"
[ -f bio/songshi338.txt ] || curl -sA "$UA" -o bio/songshi338.txt "https://zh.wikisource.org/w/index.php?action=raw&title=%E5%AE%8B%E5%8F%B2_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)/%E5%8D%B7338"
[ -f bio/wiki_sushi.txt ] || curl -sA "$UA" -o bio/wiki_sushi.txt "https://zh.wikipedia.org/w/index.php?action=raw&title=%E8%8B%8F%E8%BD%BC"
