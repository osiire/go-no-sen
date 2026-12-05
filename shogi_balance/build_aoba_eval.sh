#!/bin/sh
# AobaNNUE用エンジンに、局面の静的な点数を出す "eval" を付けた版(学習の照合用)。work/yo_v900_aoba_eval
set -e
cd "$(dirname "$0")/work"
rm -rf build_aobaeval
mkdir build_aobaeval
cp -r aoba_x/AobaNNUE/source build_aobaeval/
find build_aobaeval/source \( -name '*.o' -o -name '*.d' -o -name 'YaneuraOu-by-*' \) -delete
python3 - <<'P'
p = "build_aobaeval/source/engine/yaneuraou-engine/yaneuraou-search.cpp"
s = open(p, encoding="utf-8-sig").read()
a = '    //sync_cout << "\\n" << Eval::trace(p, *networks) << sync_endl;'
assert s.count(a) == 1
open(p, "w", encoding="utf-8").write(s.replace(a, '    sync_cout << "info string static " << Eval::evaluate(p) << sync_endl;'))
P
(cd build_aobaeval/source && nice -n 10 make -j6 tournament YANEURAOU_EDITION=YANEURAOU_ENGINE_NNUE_HALFKP_768X2_16_64 COMPILER=g++ TARGET_CPU=AVX2 > ../build.log 2>&1)
cp build_aobaeval/source/YaneuraOu-by-gcc yo_v900_aoba_eval
echo built work/yo_v900_aoba_eval
