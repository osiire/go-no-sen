#!/bin/sh
# 後手の特典ルール入りのやねうら王(NNUE)を作る。出来上がりは work/yo_bonus。
set -e
cd "$(dirname "$0")"
src=deps/yaneuraou_dl/YaneuraOu
rm -rf work/build
mkdir -p work/build
cp -r "$src/source" work/build/
find work/build/source \( -name '*.o' -o -name '*.d' -o -name 'YaneuraOu-by-*' \) -delete
rm -rf work/build/source/obj
cp bonus.h work/build/source/
python3 patch.py work/build/source
(cd work/build/source && make -j16 tournament YANEURAOU_EDITION=YANEURAOU_ENGINE_NNUE COMPILER=g++ TARGET_CPU=AVX2 > ../../build.log 2>&1)
cp work/build/source/YaneuraOu-by-gcc work/yo_bonus
echo built work/yo_bonus
