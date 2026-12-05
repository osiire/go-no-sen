#!/bin/sh
# 昼(日本時間 8:00〜21:00)だけ、生成のワーカーを8個足す(省電力コア 24-31)。夜は、対局中の1局を指し終えたら止まる。
# 足したワーカーは、daily.sh の今の回(work/dayNNN)に、同じモデル・同じ設定で追記する(IDは8〜15)。局面数の判定は daily.sh/gen.sh 側が全ファイルで数える。
# 起動: setsid nohup sh learn/extra_gen.sh > /dev/null 2>&1 < /dev/null &   止める: work/EXTRA_OFF を作る(印を消すまで足さない)
cd "$(dirname "$0")/.." || exit 1
log=work/daily.log
START_H=${EXTRA_START_H:-8}; END_H=${EXTRA_END_H:-21}
CPUS_X="24 25 26 27 28 29 30 31"
while :; do
  h=$(TZ=Asia/Tokyo date +%-H)
  line=$(grep 'generate with' $log | tail -1)
  name=$(echo "$line" | sed -n 's/.* \(day[0-9]*\): generate with .*/\1/p'); model=$(echo "$line" | sed 's/.*generate with //')
  if [ "$h" -ge $START_H ] && [ "$h" -lt $END_H ] && [ ! -e work/EXTRA_OFF ] && [ -n "$name" ] && [ -d work/$name ] && [ ! -e work/$name/GEN_DONE ] && [ ! -e work/$name/STOP ] && [ ! -e work/DAILY_STOP ]; then
    rm -f work/EXTRA_STOP
    id=8
    for cpu in $CPUS_X; do
      if ! ps -eo args | grep -q "[s]elfplay.py $name $id $cpu "; then
        ( while [ ! -e work/$name/STOP ] && [ ! -e work/EXTRA_STOP ]; do
            EXTRA_STOP_FILE=$PWD/work/EXTRA_STOP EVAL_DIR=$PWD/work/models/$model ENGINE_EXE=yo_v900_aoba_2h GEN_NODES=100000 PYTHONDONTWRITEBYTECODE=1 \
              timeout 3600 deps/venv/bin/python -X faulthandler learn/selfplay.py $name $id $cpu $(( $(cat work/$name/GEN_START) + ${DAY_SECONDS:-86400} )) >> work/$name/w$id.err 2>&1 || sleep 2
          done ) &
      fi
      id=$((id+1))
    done
  else
    touch work/EXTRA_STOP  # 夜など: 対局中の1局を指し終えたら止まる
  fi
  sleep 60
done
