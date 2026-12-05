#!/bin/sh
# AobaNNUE(768x2)に案2を入れたやねうら王V9.00を作る。出来上がりは work/yo_v900_aoba_bonus。
set -e
cd "$(dirname "$0")/work"
rm -rf build_aobabonus
mkdir build_aobabonus
cp -r aoba_x/AobaNNUE/source build_aobabonus/
find build_aobabonus/source \( -name '*.o' -o -name '*.d' -o -name 'YaneuraOu-by-*' \) -delete
cp ../bonus.h build_aobabonus/source/
(cd build_aobabonus/source && patch -p1 -s < ../../../patches/go_no_sen.patch)
(cd build_aobabonus/source && nice -n 10 make -j6 tournament YANEURAOU_EDITION=YANEURAOU_ENGINE_NNUE_HALFKP_768X2_16_64 COMPILER=g++ TARGET_CPU=AVX2 > ../build.log 2>&1)
cp build_aobabonus/source/YaneuraOu-by-gcc yo_v900_aoba_bonus
echo built work/yo_v900_aoba_bonus
