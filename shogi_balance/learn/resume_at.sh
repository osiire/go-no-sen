#!/bin/sh
# resume_at.sh <再開する時刻(unix秒)> <最初のモデル> <日番号> : 時刻まで待ってから daily.sh を始める。
cd "$(dirname "$0")/.." || exit 1
while [ "$(date +%s)" -lt "$1" ]; do sleep 30; done
echo "$(date '+%F %T') resumed" >> work/daily.log
exec learn/daily.sh $2 $3
