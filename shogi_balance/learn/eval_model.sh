#!/bin/sh
# eval_model.sh <モデルのタグ> <局数: 新モデルどうし> <局数: 対旧モデル> <1手の局面数>  省電力コア16個
cd "$(dirname "$0")/.." || exit 1
PY=deps/venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 CPUS="16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31" NEW_EVAL=$PWD/work/models/$1 BONUS_RULE_NEW2H=case2 BONUS_RULE_AOBABONUS=case2
CMP_OUT=results/self_selfnew_$1_$4.jsonl $PY compare.py selfnew $2 $4
CMP_OUT=results/cmp_newold_$1_$4.jsonl $PY compare.py newold $3 $4
$PY compare.py summary | grep "$1"
