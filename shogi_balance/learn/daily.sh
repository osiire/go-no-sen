#!/bin/sh
# 学習データは work/dayNNN_data だけ(旧 gen1 は使わない)。毎日、元のAobaNNUEの重み(train.py の --init 既定)から学び直す。
# daily.sh <最初のモデルのタグ> <開始の日番号> : 後の先ルールの自己対局(10万読み)を毎日1日分行い、
# 終わるたびに、これまでの全データで学び直して、強さが極端に落ちていなければモデルを入れ替える。
# 「日」は、実際には100万局面ごとの1回(1回約半日)。DAY_SECONDS は安全のための上限。
# 止めるには work/DAILY_STOP を作る(その日の生成が終わった後に止まる。すぐ止めるなら work/dayNNN/STOP も)。
# 環境変数: TARGET_POSITIONS(1回に貯める局面数、既定100万。これに達したら生成を止めて学習する)、CPUS(生成に使うコア、既定は省電力コア8個)、DAY_SECONDS(1日の長さ、既定86400)、
#           GATE_GAMES(入れ替え前の対戦の局数、既定100)、LR(既定5e-5)、
#           PREFIX(モデル名の頭の文字、既定m)、TRAIN_EXTRA(train.py への追加の引数。出口層だけなら --only_head)、
#           BASE_MODEL(指定すると、採用判定のあと、そのモデルとも400局対局して記録する。記録は work/base_compare.log)
cd "$(dirname "$0")/.." || exit 1
PY=deps/venv/bin/python
export PYTHONDONTWRITEBYTECODE=1
model=$1; day=$2
GEN_CPUS=${CPUS:-"16 17 18 19 20 21 22 23"}
ALL16="16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31"
log=work/daily.log
echo "$(date '+%F %T') start: model=$model day=$day commit=$(git rev-parse --short HEAD) engine=$(sha256sum work/yo_v900_aoba_2h | cut -c1-12) init=$(sha256sum work/models/$model/nn.bin | cut -c1-12)" >> $log
while [ ! -e work/DAILY_STOP ]; do
  name=$(printf "day%03d" $day)
  if [ ! -e work/$name/GEN_DONE ]; then  # 生成が済んだ回は、やり直さず変換から続ける
    mkdir -p work/$name; [ -e work/$name/GEN_START ] || date +%s > work/$name/GEN_START
    echo "$(date '+%F %T') $name: generate with $model" >> $log
    TARGET=${TARGET_POSITIONS:-1000000} CPUS="$GEN_CPUS" EVAL_DIR=$PWD/work/models/$model ENGINE_EXE=yo_v900_aoba_2h GEN_NODES=100000 \
      learn/gen.sh $name $(( $(cat work/$name/GEN_START) + ${DAY_SECONDS:-86400} ))
    n=$(cat work/$name/w*.txt | wc -l)
    # 温度の安全装置などで目標に届かず止まったときは、学習に進まず、冷めてから生成を続ける(2026-12-05の教訓)
    if [ "$n" -lt "${TARGET_POSITIONS:-1000000}" ] && [ "$(date +%s)" -lt $(( $(cat work/$name/GEN_START) + ${DAY_SECONDS:-86400} )) ]; then
      echo "$(date '+%F %T') $name: 目標の前に止まった($n局面)。15分待って続ける" >> $log; sleep 900; continue
    fi
    touch work/$name/GEN_DONE
    echo "$(date '+%F %T') $name: generated $n positions" >> $log
  fi
  ok=0
  for try in 1 2 3; do  # 変換は一過性で失敗することがあった(2026-12-03)ので、3回まで再試行
    $PY learn/convert.py $name >> $log 2>&1 && { ok=1; break; }
    echo "$(date '+%F %T') $name: convert failed (try $try)" >> $log
  done
  [ $ok = 1 ] || { echo "convert failed" >> $log; sleep 600; continue; }
  data=""; for d in $(ls -d work/day[0-9][0-9][0-9]_data | sed 's|work/||; s|_data||'); do data="$data $d"; done
  new=${PREFIX:-m}$(printf "%03d" $day)
  $PY learn/train.py --data $data --tag $new --lr ${LR:-5e-5} --epochs 3 $TRAIN_EXTRA 2>&1 | grep -E "^(train|start|epoch)" | cut -c1-160 >> $log
  [ -e work/models/$new/nn.bin ] || { echo "train failed" >> $log; day=$((day+1)); continue; }
  CPUS="$ALL16" NEW_EVAL=$PWD/work/models/$new PREV_EVAL=$PWD/work/models/$model BONUS_RULE_NEW2H=case2 BONUS_RULE_PREV2H=case2 \
    CMP_OUT=results/cmp_newprev_${new}_20000.jsonl $PY compare.py newprev ${GATE_GAMES:-100} 20000 2>&1 | tail -2 >> $log
  score=$(tail -1 results/cmp_newprev_${new}_20000.jsonl >/dev/null 2>&1; $PY -c "
import json;r=[json.loads(x)['aoba'] for x in open('results/cmp_newprev_${new}_20000.jsonl')];print(sum(r)/len(r) if r else 0)")
  echo "$(date '+%F %T') $name: $new vs $model score $score" >> $log
  if [ "$($PY -c "print(1 if $score >= 0.45 else 0)")" = 1 ]; then model=$new; echo "$(date '+%F %T') $name: adopted $new" >> $log
  else echo "$(date '+%F %T') $name: kept $model" >> $log; fi
  if [ -n "$BASE_MODEL" ] && [ -e work/models/$new/nn.bin ]; then  # 元のモデルとの対局を記録する
    CPUS="$ALL16" NEW_EVAL=$PWD/work/models/$new PREV_EVAL=$PWD/work/models/$BASE_MODEL BONUS_RULE_NEW2H=case2 BONUS_RULE_PREV2H=case2 \
      CMP_OUT=results/cmp_${new}_vs_${BASE_MODEL}_400.jsonl $PY compare.py newprev 400 20000 > /dev/null 2>&1
    $PY -c "
import json,math
r=[json.loads(x)['aoba'] for x in open('results/cmp_${new}_vs_${BASE_MODEL}_400.jsonl')]
s=sum(r)/len(r)
print('$(date '+%F %T') ${new} vs ${BASE_MODEL}: %d局 得点率 %.3f Elo %+.0f' % (len(r), s, -400*math.log10(1/s-1)))" >> work/base_compare.log 2>&1
  fi
  day=$((day+1))
done
