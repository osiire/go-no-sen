#!/bin/sh
# 通常と案2を、1手2万局面と20万局面で各1000局。途中で止めても再開できる。
cd "$(dirname "$0")" || exit 1
export PYTHONDONTWRITEBYTECODE=1
for nodes in 20000 200000; do
    for rule in normal case2; do
        deps/venv/bin/python match.py play $rule 1000 $nodes
        echo "done $rule $nodes $(TZ=Asia/Tokyo date +%H:%M) $(sensors | awk '/Package id/{print $4}')"
    done
done
deps/venv/bin/python match.py summary
