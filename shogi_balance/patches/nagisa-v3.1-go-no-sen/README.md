# NAGISA_V3.1 用パッチ(後の先ルール、純粋版)

- ベース: https://github.com/keinoda/YaneuraOu のタグ `nagisa-v3.1`(コミット `640f4656`)。エンジンのソースは GPL-3.0。評価関数のライセンスは、このリポジトリでは確認していない。
- 形式: `git format-patch`。リポジトリの直下で `git am patches/nagisa-v3.1-go-no-sen/000[123]-*.patch`。
- 評価関数は元のまま(先手番・後手番で評価を分けない)。全部当てて `script/build_go_no_sen.sh` を実行すれば、同じバイナリができる(同じコンパイラなら)。9.96git 用のパッチ(`patches/yaneuraou-996git/`)と同じ作りで、`bonus.h`(0001)は同じファイル。

## ワンコマンドで作る

```
shogi_balance/patches/nagisa-v3.1-go-no-sen/build_auto.sh [出力ファイル]
```

NAGISA_V3.1(タグ `nagisa-v3.1`)を GitHub から取得し、パッチ3本を当て、ビルドまで行う。取得先は `./nagisa-v3.1-src`(`SRC_DIR` で変更可。既に存在すると止まる)。必要なもの: git、make、clang++ または g++、python3、ネットワーク。評価関数は含まれない。以下は、手で行う場合の説明。

| パッチ | 内容 | 変更の大きさ |
|---|---|---|
| 0001 | 審判 `source/bonus.h` の追加。玉が盤から消えた後も指せる、小さな自己完結の盤。呼び出し側はまだない | 新規ファイル 1つ |
| 0002 | 探索: 詰まされた後手が特典で勝つなら、勝ちとして扱う(`mate_in(ply + 3)`)。1手詰めの近道は、特典が成立する手には使わない。千日手・優等/劣等局面の近道より、特典の判定を先にする | `yaneuraou-search.cpp` のみ(補助関数3つ、呼び出し7か所) |
| 0003 | ビルドスクリプト `script/build_go_no_sen.sh` | 新規ファイル 1つ |

- ルールは実行時の環境変数 `BONUS_RULE=normal|go-no-sen` で選ぶ(未設定は `normal`。`normal` ならパッチなしと同じ動き)。
- ビルド設定は、公式の `nagisa-v3` ターゲット(`docs/nagisa-v3-build.md`)と同じ(エディション `..._1024_15_64_ls9`、`-DHASH_KEY_BITS=128 -DTT_CLUSTER_SIZE=4 -DUSE_LAZY_EVALUATE`)。公式は clang++ だが、無ければ g++ を使う。
- 実行時は USI の `EvalDir`(`nn.bin`・`progress.bin`・`eval_options.txt`)と `FV_SCALE 28` を指定する。`eval_options.txt` の `LS_PROGRESS_COEFF` は `progress.bin` とファイル名だけにすること(フォルダ付きだと、エンジンの起動場所基準で探されて見つからず、黙って別の進行度の方式に切り替わる)。

## 確認したこと

- 素の `nagisa-v3.1`(同じビルド設定)と、通常ルールで、100局面(2万ノード)の点・ノード数・最善手が全部一致した。
- 再現の確認(2026-12-21): パッチの元になったコミットの木と、`build_auto.sh` で取得から作ったものを、別のフォルダでビルドし、バイナリの sha256 が一致した: `00ab7cc02ad9b5afcd59cc551d8cd433e0384bb97e17f88d8fb28bb426b80476`(Ubuntu 26.04.1、g++ 15.2.0、`TARGET_CPU=AVX2`)。コンパイラや `TARGET_CPU` が違えば、バイナリは変わりうる(動作は同じ)。
