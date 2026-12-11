#!/bin/sh
# やねうら王 9.96git(e2cc021)に「後の先ルール」だけを入れたエンジンを作る(評価関数は元のまま。先手番・後手番で評価を分けない)。
# 使い方: ./build_996pure.sh <エディション> <出力名>
#   水匠5     : YANEURAOU_ENGINE_NNUE                          work/yo_996_suisho
#   AobaNNUE  : YANEURAOU_ENGINE_NNUE_HALFKP_768X2_16_64       work/yo_996_aoba
#   つようら王 : SFNN_ka2_4096_8_64_progress8                   work/yo_996_tuyo
# 適用するパッチは patches/yaneuraou-996git/0001(審判 bonus.h)と 0002(探索)だけ。実行時は BONUS_RULE=normal|case2 と、USI の EvalDir を指定する。
# 速度のオプション(評価値は変わらない)は EXTRA_CPPFLAGS で変えられる。測定の再現性のため、既定では付けない。
set -e
EDITION=${1:?エディション}
OUT=${2:?出力名}
EXTRA_CPPFLAGS=${EXTRA_CPPFLAGS-""}
cd "$(dirname "$0")/work"
B=build_996pure_$OUT
rm -rf $B
mkdir -p $B/bin
ln -sf "$PWD/../deps/venv/bin/python" $B/bin/python   # Makefile が python を呼ぶ
cp -r ../deps/yaneuraou_dl/YaneuraOu/source $B/
cp -r ../deps/yaneuraou_dl/YaneuraOu/tools $B/
find $B/source \( -name '*.o' -o -name '*.d' -o -name 'YaneuraOu-by-*' \) -delete
(cd $B && for p in ../../patches/yaneuraou-996git/000[12]-*.patch; do patch -p1 -s < $p; done)
(cd $B/source && PATH="$PWD/../bin:$PATH" nice -n 10 make -j${JOBS:-8} tournament YANEURAOU_EDITION=$EDITION COMPILER=g++ TARGET_CPU=${TARGET_CPU:-AVX2} EXTRA_CPPFLAGS="$EXTRA_CPPFLAGS" > ../build.log 2>&1)
cp $B/source/YaneuraOu-by-gcc $OUT
echo built work/$OUT
