#!/bin/sh
# やねうら王 9.96git を取得し、後の先ルールのパッチを当て、ビルドまで全部行う。
# Fetch YaneuraOu 9.96git, apply the Go-no-sen patches, and build, all in one go.
#
# Usage:  build_auto.sh <suisho5|aoba|tuyoura|EDITION> [OUTPUT]
#   suisho5 / aoba / tuyoura / EDITION の意味は build_go_no_sen.sh(パッチ 0003)と同じ。
#   OUTPUT の既定は ./YaneuraOu-go-no-sen-<name>。
# 環境変数(省略可): SRC_DIR(取得先。既定 ./yaneuraou-996git-src)、COMPILER、TARGET_CPU、JOBS、PYTHON、EXTRA_CPPFLAGS
# 必要なもの: git, make, g++, python3, ネットワーク(GitHub)。評価関数は含まれない(USI の EvalDir で渡す)。
set -e
NAME=${1:?usage: build_auto.sh <suisho5|aoba|tuyoura|EDITION> [OUTPUT]}
PATCHES=$(cd "$(dirname "$0")" && pwd)
OUT=${2:-"$PWD/YaneuraOu-go-no-sen-$NAME"}
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT" ;; esac
SRC_DIR=${SRC_DIR:-"$PWD/yaneuraou-996git-src"}
COMMIT=e2cc021

if [ -e "$SRC_DIR" ]; then
    echo "$SRC_DIR already exists. Remove it or set SRC_DIR to another folder." >&2
    exit 1
fi
mkdir -p "$SRC_DIR"
cd "$SRC_DIR"
git init -q .
git remote add origin https://github.com/yaneurao/YaneuraOu.git
# 全履歴は要らない。9.96git の位置(e2cc021)だけを取る。
git fetch -q origin master
git checkout -q --detach "$COMMIT"
git -c user.name=go-no-sen -c user.email=go-no-sen@example.invalid am "$PATCHES"/000[123]-*.patch
"$SRC_DIR/tools/build/build_go_no_sen.sh" "$NAME" "$OUT"
