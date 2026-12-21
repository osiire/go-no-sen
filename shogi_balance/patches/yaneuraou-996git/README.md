# やねうら王 9.96git 用パッチ(後の先ルール)

- ベース: YaneuraOu https://github.com/yaneurao/YaneuraOu の `e2cc021`(9.96git、2026-11-28、"Clarify qsearch mate detection comments")。
- 形式: `git format-patch`。リポジトリの直下で `git am patches/yaneuraou-996git/000[123]-*.patch`(または `patch -p1 < 各パッチ`)。
- 評価関数は元のまま。評価関数の構造は変えない(先手番・後手番で評価を分けない)。全部当てて `tools/build/build_go_no_sen.sh` を実行すれば、同じバイナリができる(同じコンパイラなら)。

## 後の先ルール(0001〜0003)

最初に公開した版(後手が詰まされたあと、先手が後手玉を取り、後手・先手・後手と続く版)のパッチは、[`../../shoki/patches/`](../../shoki/patches/) にある。

| パッチ | 内容 | 変更の大きさ |
|---|---|---|
| 0001 | 審判 `source/bonus.h` の追加。玉が盤から消えた後も指せる、小さな自己完結の盤。呼び出し側はまだない | 新規ファイル 1つ |
| 0002 | 探索: 詰まされた後手が特典で勝つなら、勝ちとして扱う(`mate_in(ply + 3)`)。1手詰めの近道は、特典が成立する手には使わない。千日手・優等/劣等局面の近道より、特典の判定を先にする | `yaneuraou-search.cpp` のみ(補助関数3つ、呼び出し7か所) |
| 0003 | ビルドスクリプト `tools/build/build_go_no_sen.sh`(評価関数の種類ごとのエディションを選ぶ) | 新規ファイル 1つ |

- ルールは実行時の環境変数 `BONUS_RULE=normal|go-no-sen` で選ぶ(未設定は `normal`。`normal` ならパッチなしと同じ動き)。
- 後の先ルール(`go-no-sen`): 後手が詰まされたとき、後手は王手を無視して、玉以外の駒で1手指せる(玉は詰まされているので動かせない。利きは残る)。その手で先手玉を詰ませれば後手の勝ち、詰ませられなければ先手の勝ち。先手は後手玉を取って王手を外すことはできない。打ち歩詰めは禁止のまま。

## ワンコマンドで作る

```
shogi_balance/patches/yaneuraou-996git/build_auto.sh <suisho5|aoba|tuyoura> [出力ファイル]
```

やねうら王を GitHub から取得し(`e2cc021`)、パッチ3本を当て、ビルドまで行う。取得先は `./yaneuraou-996git-src`(`SRC_DIR` で変更可。既に存在すると止まる)。必要なもの: git、make、g++、python3、ネットワーク。評価関数は含まれない。以下は、手で行う場合の説明。

## ビルドと使い方

やねうら王のリポジトリの直下で、`tools/build/build_go_no_sen.sh <suisho5|aoba|tuyoura|EDITION> [出力先]`。評価関数の構造はコンパイル時に決まるので、評価関数の種類ごとに1つずつビルドする(探索のコードは同じ)。

| 引数 | エディション | 評価関数の例 | FV_SCALE の例 |
|---|---|---|---|
| `suisho5` | `YANEURAOU_ENGINE_NNUE` | 水匠5 | 24 |
| `aoba` | `YANEURAOU_ENGINE_NNUE_HALFKP_768X2_16_64` | AobaNNUE | 40 |
| `tuyoura` | `SFNN_ka2_4096_8_64_progress8` | つようら王11mini | 24 |

- AobaNNUE は 9.96git が構造のヘッダーを動的に作る(`tools/build/nnue_arch_gen.py`)ので、構造を足すパッチは要らない。
- 実行時は `BONUS_RULE=normal|go-no-sen` と、USI の `EvalDir`・`FV_SCALE` を指定する。

## 確認したこと

- 通常ルール(`BONUS_RULE` 未設定)で、素のソースと、100局面(2万ノード)の点・ノード数・最善手が全部一致した(つようら王11mini と NAGISA_V3.1 で確認)。
- 後の先ルールの判定は、独立に書いた別の実装と照合して一致した。
- 再現の確認(2026-12-21): 素の 9.96git(`e2cc021`)の上にパッチのコミットを作った木(パッチの元)と、`build_auto.sh tuyoura` で取得から作ったものを、別のフォルダでビルドし、バイナリの sha256 が一致した: `594f58edfb33c86693c552aa3eb9a99fe6f471885f0396ed34b88a06ae8d88b3`(Ubuntu 26.04.1、g++ 15.2.0、`TARGET_CPU=AVX2`、`EXTRA_CPPFLAGS` なし)。`suisho5`・`aoba` は、この版ではビルドの再現を確認していない。コンパイラのバージョンや `TARGET_CPU` が違えば、バイナリは変わりうる(動作は同じ)。

## ライセンスなど

- 作者表記: 小笠原 <s.ogasawara8@gmail.com>。
- やねうら王本体は GPLv3。つようら王11mini の評価関数は MIT(やねうら王プロジェクト)。
