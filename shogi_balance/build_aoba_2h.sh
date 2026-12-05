#!/bin/sh
# 案2入り + 出口が2つ(先手番用・後手番用)のAobaNNUE形式エンジン + "eval"で静的な点数を出す。work/yo_v900_aoba_2h
# nn.bin は出口が2行(w3: 2x64, b3: 2)で、ヘッダの全体ハッシュも変わる(learn/halfkp768.py の HEADS=2)。
set -e
cd "$(dirname "$0")/work"
rm -rf build_aoba2h
mkdir build_aoba2h
cp -r aoba_x/AobaNNUE/source build_aoba2h/
find build_aoba2h/source \( -name '*.o' -o -name '*.d' -o -name 'YaneuraOu-by-*' \) -delete
cp ../bonus.h build_aoba2h/source/
(cd build_aoba2h/source && patch -p1 -s < ../../../patches/go_no_sen.patch && patch -p1 -s < ../../../patches/two_heads.patch)
(cd build_aoba2h/source && nice -n 10 make -j6 tournament YANEURAOU_EDITION=YANEURAOU_ENGINE_NNUE_HALFKP_768X2_16_64 COMPILER=g++ TARGET_CPU=AVX2 > ../build.log 2>&1)
OUT=${OUT:-yo_v900_aoba_2h}  # 別名で作れば、動いているエンジンを上書きしない
cp build_aoba2h/source/YaneuraOu-by-gcc $OUT
echo built work/$OUT
