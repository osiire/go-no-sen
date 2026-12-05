#!/bin/sh
# self_new.sh <タグ>... : 各モデルの新モデルどうし(後の先ルール)を1手20万局面で400局。省電力コア16個。
cd "$(dirname "$0")/.." || exit 1
PY=deps/venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 CPUS="16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31" BONUS_RULE_NEW2H=case2
for t in "$@"; do
  NEW_EVAL=$PWD/work/models/$t CMP_OUT=results/self_selfnew_${t}_200000.jsonl $PY compare.py selfnew 400 200000
done
$PY compare.py summary | grep selfnew
