#!/bin/sh
# gen.sh <出力名> <止める時刻(unix秒)>  省電力コア16個で案2の自己対局。work/<出力名>/STOP を作ると止まる。
# 環境変数 TARGET を指定すると、記録した局面の合計(既存分を含む)がその数に達したら止まる(対局中の分は最後まで指すので、少し超える)。
cd "$(dirname "$0")/.." || exit 1
out=work/$1; mkdir -p "$out"; rm -f "$out/STOP"
id=0
for cpu in ${CPUS:-16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31}; do
  ( while [ ! -e "$out/STOP" ] && [ "$(date +%s)" -lt "$2" ]; do
      PYTHONDONTWRITEBYTECODE=1 timeout 3600 deps/venv/bin/python -X faulthandler learn/selfplay.py $1 $id $cpu $2 >> "$out/w$id.err" 2>&1 || sleep 2
    done ) &
  id=$((id+1))
done
while [ ! -e "$out/STOP" ] && [ "$(date +%s)" -lt "$2" ]; do
  sleep 60
  t=$(for h in /sys/class/hwmon/hwmon*; do [ "$(cat $h/name)" = coretemp ] && cat $h/temp1_input; done)
  n=$(cat $out/w*.txt | wc -l)
  echo "$(date '+%T') positions $n cpu $((t/1000))C" >> "$out/progress.log"
  [ -n "$TARGET" ] && [ "$n" -ge "$TARGET" ] && touch "$out/STOP"
  [ "$t" -ge 92000 ] && touch "$out/STOP"
done
touch "$out/STOP"; wait
