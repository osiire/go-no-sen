#!/bin/sh
# コンテナ内で実行。/w/port を読み、/w/out に出力する
cp -a /w/port /tmp/src && cd /tmp/src/source || exit 1
# 上流の既定(スレッド32本、スタック64MB)はスマホには重いので減らす
sed -i -e 's/PTHREAD_POOL_SIZE=32/PTHREAD_POOL_SIZE=4/' -e 's/STACK_SIZE=67108864/STACK_SIZE=8388608/' Makefile
make -j12 tournament COMPILER=em++ TARGET_CPU=WASM \
  YANEURAOU_EDITION=SFNN_ka2_4096_8_64_progress8 PYTHON=python3 \
  EXTRA_CPPFLAGS="-DBONUS_RULE_DEFAULT=1" \
  EM_INITIAL_MEMORY_SIZE=67108864 \
  TARGET=../yaneuraou.js EM_EXPORT_NAME=YaneuraOu_GoNoSen
rc=$?; cp /tmp/src/yaneuraou.* /w/out/; chown $1 /w/out/*; exit $rc
