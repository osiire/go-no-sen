# やねうら王 9.96git 用パッチ(後の先ルール)

- ベース: YaneuraOu https://github.com/yaneurao/YaneuraOu の `e2cc021`(9.96git、2026-11-28、"Clarify qsearch mate detection comments")。
- 形式: `git format-patch`。リポジトリの直下で `git am patches/yaneuraou-996git/000[123]-*.patch`(または `patch -p1 < 各パッチ`)。
- 評価関数は元のまま。**このフォルダの全部(0001〜0003)が「後の先ルール」で、評価関数の構造は変えない**(先手番・後手番で評価を分けない)。全部当てて `tools/build/build_go_no_sen.sh` を実行すれば、同じバイナリができる(同じコンパイラなら)。出口を手番で分ける実験用のパッチは、別のフォルダ `patches/yaneuraou-996git-experimental/`(0004・0005)に分けた。

## 後の先ルール(0001〜0003)

| パッチ | 内容 | 変更の大きさ |
|---|---|---|
| 0001 | 審判 `source/bonus.h` の追加。玉が盤から消えた後も指せる、小さな自己完結の盤。呼び出し側はまだない | 新規ファイル 1つ |
| 0002 | 探索: 詰まされた後手が特典で勝つなら、勝ちとして扱う(`mate_in(ply + 3)`)。1手詰めの近道は、特典が成立する手には使わない。千日手・優等/劣等局面の近道より、特典の判定を先にする | `yaneuraou-search.cpp` のみ(補助関数3つ、呼び出し7か所) |
| 0003 | ビルドスクリプト `tools/build/build_go_no_sen.sh`(評価関数の種類ごとのエディションを選ぶ) | 新規ファイル 1つ |

- ルールは実行時の環境変数 `BONUS_RULE=normal|case2` で選ぶ(未設定は `normal`。`normal` ならパッチなしと同じ動き)。
- 後の先ルール(case2): 後手が詰まされたとき、先手が後手玉を取り、続けて 後手・先手・後手 が1手ずつ指す。最後の後手の手で先手玉を取れれば後手の勝ち、取れなければ先手の勝ち。打ち歩詰めは禁止のまま。

## ビルドと使い方

やねうら王のリポジトリの直下で、`tools/build/build_go_no_sen.sh <suisho5|aoba|tuyoura|EDITION> [出力先]`。評価関数の構造はコンパイル時に決まるので、評価関数の種類ごとに1つずつビルドする(探索のコードは同じ)。

| 引数 | エディション | 評価関数の例 | FV_SCALE の例 |
|---|---|---|---|
| `suisho5` | `YANEURAOU_ENGINE_NNUE` | 水匠5 | 24 |
| `aoba` | `YANEURAOU_ENGINE_NNUE_HALFKP_768X2_16_64` | AobaNNUE | 40 |
| `tuyoura` | `SFNN_ka2_4096_8_64_progress8` | つようら王11mini | 24 |

- AobaNNUE は 9.96git が構造のヘッダーを動的に作る(`tools/build/nnue_arch_gen.py`)ので、構造を足すパッチは要らない。
- 実行時は `BONUS_RULE=normal|case2` と、USI の `EvalDir`・`FV_SCALE` を指定する。
- このリポジトリでの手軽な版: `./build_996pure.sh <エディション> <出力名>`(`work/` 以下に作る)。
- 確認の方法: `learn/check_same_search.py`(2つのエンジンが同じ局面で同じ点・最善手を出すか)。

## 再現の確認(同じバイナリになるか)

素の 9.96git(`e2cc021`)をクローンし、`git am patches/yaneuraou-996git/000[123]-*.patch` で3本を当て、`tools/build/build_go_no_sen.sh <名前> <出力>` を実行した。クローン先のフォルダを変えて2回ビルドし、AobaNNUE 版のバイナリの sha256 が一致することを確認した(コミットの ID はパッチ適用の日時で変わるが、バイナリには入らない)。

環境: Ubuntu 22.04.5、g++ 11.4.0(Ubuntu 11.4.0-1ubuntu1~22.04.3)、`TARGET_CPU=AVX2`、`EXTRA_CPPFLAGS` なし。

| 引数 | sha256 |
|---|---|
| `suisho5` | `996a70366bb51aee14f76412610a958ddff74edaa0f22342f5370341667c14dd` |
| `aoba` | `9e12d2437e32acdaf19b4234acf884aa9ebfb49f5d57b5f7eb8370b8d093dd8f` |
| `tuyoura` | `a1191abcdbb56120800dbba885537d3dce069e383bd108ec33a8fd17f3fb70be` |

コンパイラのバージョンや `TARGET_CPU` が違えば、バイナリは変わりうる(動作は同じ)。

## 実験用(`patches/yaneuraou-996git-experimental/` の 0004・0005。純粋な測定には使わない。0001〜0003 の後に当てる)

- 0004: SFNN の層の組を「進行度 × 手番の色」で選ぶ(`kLayerStacks = LayerStacks * 2`)。元の nn.bin は `learn/sfnn_two_heads.py` で変換する。`eval` コマンドで静的評価を出す。ビルドは `./build_tuyo_2h.sh`。
- 0005: 後手玉の危険度の組を足す(`LAST=0005 ./build_tuyo_2h.sh`)。

## ライセンスなど

- 作者表記: 小笠原 <s.ogasawara8@gmail.com>。
- やねうら王本体は GPLv3。つようら王11mini の評価関数は MIT(やねうら王プロジェクト)。
