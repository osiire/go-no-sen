#!/bin/sh
# 使い方: shogi_balance/build_aoba.sh。AobaNNUEのソース(やねうら王V9.00ベース)から、評価関数だけ違う2つを作る。
#   yo_v900_suisho = 標準NNUE(halfkp256) 水匠5用,  yo_v900_aoba = halfkp_768x2_16_64 AobaNNUE用
set -e
cd "$(dirname "$0")/work"
for name in suisho aoba; do
    rm -rf build_$name
    mkdir build_$name
    cp -r aoba_x/AobaNNUE/source build_$name/
    find build_$name/source \( -name '*.o' -o -name '*.d' -o -name 'YaneuraOu-by-*' \) -delete
    if [ $name = suisho ]; then edition=YANEURAOU_ENGINE_NNUE; else edition=YANEURAOU_ENGINE_NNUE_HALFKP_768X2_16_64; fi
    (cd build_$name/source && nice -n 10 make -j8 tournament YANEURAOU_EDITION=$edition COMPILER=g++ TARGET_CPU=AVX2 > ../build.log 2>&1)
    cp build_$name/source/YaneuraOu-by-gcc yo_v900_$name
    echo "built yo_v900_$name"
done
