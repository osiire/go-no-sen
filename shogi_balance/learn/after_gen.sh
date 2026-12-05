#!/bin/sh
# after_gen.sh <データ名> <タグ前置き>: 生成(gen.sh)の終了を待ち、変換して、学習率2通りで学習する。経過は work/<データ名>_train.log
cd "$(dirname "$0")/.." || exit 1
while [ ! -e work/$1/STOP ]; do sleep 30; done
sleep 20
PY=deps/venv/bin/python
export PYTHONDONTWRITEBYTECODE=1
$PY learn/convert.py $1
for lr in 3e-4 1e-3; do
  $PY learn/train.py --data $1 --tag $2_lr$lr --lr $lr --epochs 4 
done
echo finished
