#!/bin/sh
# AI対局に使うファイルを web/engine/ に集める(Git には入れない)。
# エンジンは patches/yaneuraou-head-go-no-sen/README.md の手順でビルドしたもの。
set -e
cd "$(dirname "$0")"
OUT=${1:-../work/wasm_build/out}
mkdir -p web/engine
cp "$OUT"/yaneuraou.js "$OUT"/yaneuraou.wasm "$OUT"/yaneuraou.worker.js web/engine/
# 第2引数: つようら王11mini の nn.bin と progress.bin があるフォルダ
EVAL=${2:-../deps/tuyoura/eval_mini}
cp "$EVAL"/nn.bin "$EVAL"/progress.bin web/engine/
cp LICENSE-tsuyoura.txt web/engine/
echo "web/engine/ を用意しました"
