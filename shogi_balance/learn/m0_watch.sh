#!/bin/sh
# 採用されたモデルを、元の重み(m000)と400局対局させて記録する。daily.sh とは別に動く(daily.sh を書き換えずに済ませるため)。
# 対局は省電力でない8コア(CPU 0,2,...,14)で行う。生成は省電力コア 16-23 なので重ならない。
cd "$(dirname "$0")/.."
PY=deps/venv/bin/python
LOG=work/m0_compare.log
while :; do
  for d in work/models/m[0-9][0-9][0-9]; do
    m=$(basename $d)
    [ "$m" = m000 ] && continue
    out=results/cmp_${m}_vs_m000_400.jsonl
    [ -e $out ] && continue
    grep -q "adopted $m\$" work/daily.log || continue
    # 採用判定の対局が終わって、次の生成が始まるまで待つ
    grep -q "generate with $m\$" work/daily.log || continue
    CPUS="0 2 4 6 8 10 12 14" NEW_EVAL=$PWD/work/models/$m PREV_EVAL=$PWD/work/models/m000 BONUS_RULE_NEW2H=case2 BONUS_RULE_PREV2H=case2 \
      CMP_OUT=$out $PY compare.py newprev 400 20000 >/dev/null 2>&1
    $PY - $out $m >> $LOG <<'P'
import json, math, sys, datetime
elo = lambda p: -400 * math.log10(1 / p - 1)
r = [json.loads(x) for x in open(sys.argv[1])]
n = len(r); s = sum(x["aoba"] for x in r) / n
pr = {}
for x in r: pr.setdefault(x["game"] // 2, []).append(x["aoba"])
v = [sum(a) / 2 for a in pr.values() if len(a) == 2]; mu = sum(v) / len(v)
se = math.sqrt(sum((a - mu) ** 2 for a in v) / (len(v) - 1) / len(v))
print(f"{datetime.datetime.now():%F %T} {sys.argv[2]} vs m000: {n}局 得点率 {s:.3f} Elo {elo(s):+.0f} (95% {elo(s-1.96*se):+.0f} .. {elo(s+1.96*se):+.0f})")
P
  done
  sleep 300
done
