#!/bin/sh
# 後の先ルール入り(patches/yaneuraou-996git/ と -experimental/ の *.patch、git format-patch 形式、ベースは e2cc021)+ 出口の組が16(進行度8段階 x 手番の色)のつようら王(SFNN_ka2_4096_8_64_progress8)形式エンジン + "eval"で静的な点数を出す。
# 元のソース: deps/yaneuraou_dl/YaneuraOu(9.96git、2026-11-28)。評価関数は learn/sfnn_two_heads.py で16組にした nn.bin を使う。
# 速度のオプション(ソースの nnue/architectures/README.md の推奨。評価値は変わらない)を既定で付ける: 約1.4〜1.6倍速い。EXTRA_CPPFLAGS を空にすれば付けない。
EXTRA_CPPFLAGS=${EXTRA_CPPFLAGS-"-DUSE_LAZY_EVALUATE=4 -DUSE_FINNY_TABLES -DUSE_FINNY_RESET -DNNUE_FT_SPARSE8"}
# 実行時は BONUS_RULE=normal|case2 と、USI の EvalDir を指定する。work/yo_v996_tuyo_2h ができる。
set -e
cd "$(dirname "$0")/work"
rm -rf build_tuyo2h
mkdir -p build_tuyo2h/bin
ln -sf "$PWD/../deps/venv/bin/python" build_tuyo2h/bin/python   # Makefile が python を呼ぶ
cp -r ../deps/yaneuraou_dl/YaneuraOu/source build_tuyo2h/
cp -r ../deps/yaneuraou_dl/YaneuraOu/tools build_tuyo2h/
find build_tuyo2h/source \( -name '*.o' -o -name '*.d' -o -name 'YaneuraOu-by-*' \) -delete
# git形式のパッチ(bonus.h の追加を含む)を、やねうら王のリポジトリの直下(source/ の親)で当てる
(cd build_tuyo2h && for p in ../../patches/yaneuraou-996git/*.patch ../../patches/yaneuraou-996git-experimental/*.patch; do n=$(basename $p | cut -c1-4); [ "$n" -gt "${LAST:-0004}" ] && continue; patch -p1 -s < $p; done)  # LAST=0005 で、後手玉の危険度の組(48組)も入れる
(cd build_tuyo2h/source && PATH="$PWD/../bin:$PATH" nice -n 10 make -j8 tournament YANEURAOU_EDITION=SFNN_ka2_4096_8_64_progress8 COMPILER=g++ TARGET_CPU=${TARGET_CPU:-AVX2} EXTRA_CPPFLAGS="$EXTRA_CPPFLAGS" > ../build.log 2>&1)
OUT=${OUT:-yo_v996_tuyo_2h}
cp build_tuyo2h/source/YaneuraOu-by-gcc $OUT
echo built work/$OUT
