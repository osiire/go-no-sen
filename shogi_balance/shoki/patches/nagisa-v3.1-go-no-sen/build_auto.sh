#!/bin/sh
# NAGISA_V3.1 を取得し、後の先ルールのパッチを当て、ビルドまで全部行う。
# Fetch NAGISA_V3.1, apply the Go-no-sen patches, and build, all in one go.
#
# Usage:  build_auto.sh [OUTPUT]      OUTPUT の既定は ./NAGISA_V3-go-no-sen
# 環境変数(省略可): SRC_DIR(取得先。既定 ./nagisa-v3.1-src)、COMPILER、TARGET_CPU、JOBS
# 必要なもの: git, make, clang++ または g++, python3, ネットワーク(GitHub)。評価関数は含まれない(USI の EvalDir で渡す)。
set -e
PATCHES=$(cd "$(dirname "$0")" && pwd)
OUT=${1:-"$PWD/NAGISA_V3-go-no-sen"}
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT" ;; esac
SRC_DIR=${SRC_DIR:-"$PWD/nagisa-v3.1-src"}

if [ -e "$SRC_DIR" ]; then
    echo "$SRC_DIR already exists. Remove it or set SRC_DIR to another folder." >&2
    exit 1
fi
mkdir -p "$SRC_DIR"
cd "$SRC_DIR"
git init -q .
git remote add origin https://github.com/keinoda/YaneuraOu.git
git fetch -q --depth=1 origin tag nagisa-v3.1
git checkout -q --detach nagisa-v3.1
git -c user.name=go-no-sen -c user.email=go-no-sen@example.invalid am "$PATCHES"/000[123]-*.patch
"$SRC_DIR/script/build_go_no_sen.sh" "$OUT"
