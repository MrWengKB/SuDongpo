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
