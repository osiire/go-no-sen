# shogi_balance

後の先ルール(後手が詰まされたとき、後手が玉以外の駒で王手放置の1手を指し、先手玉を詰ませれば後手の勝ち)を、将棋エンジンに入れて自己対局させる道具と、ルールを体験できるブラウザアプリ。ルールの全文は `../docs/go-no-sen-rule.md`。

最初に公開した版(初期版)の資料・パッチ・スクリプトは [`shoki/`](shoki/) にある。

## 中身

| パス | 役割 |
|---|---|
| `bonus.h` | 審判。後手が詰まされた局面で、後手が勝てるかを判定する小さな自己完結の盤。環境変数 `BONUS_RULE=normal\|go-no-sen` でルールを選ぶ |
| `patches/yaneuraou-996git/` | やねうら王 9.96git に審判と探索の修正を入れるパッチとビルドスクリプト |
| `patches/nagisa-v3.1-go-no-sen/` | NAGISA_V3.1 用の同じパッチ |
| `patches/yaneuraou-head-go-no-sen/` | やねうら王 HEAD 用のパッチと、体験アプリの AI 用の WASM ビルド手順 |
| `selfplay.py` | 同じエンジンどうしの自己対局と集計 |
| `openings.txt` | 自己対局の開始局面(序盤8手、1000個) |
| `tests/` | 審判・体験アプリ・WASM エンジンのテスト(別実装との照合、固定データ) |
| `play/` | 体験アプリ |
| `shoki/` | 初期版(最初に公開した版)の資料・パッチ・スクリプト |

## 自己対局を再現する

1. エンジンを作る。`patches/yaneuraou-996git/build_auto.sh <suisho5|aoba|tuyoura>`(NAGISA は `patches/nagisa-v3.1-go-no-sen/build_auto.sh`)が、ソースの取得、パッチ当て、ビルドまで全部行う。手で行う場合は、各 `patches/*/README.md` を参照。
2. 評価関数を用意する(評価関数は含まれない。配布元で利用条件を確認すること)。
3. 自己対局する。`cshogi` が要る(`pip install cshogi`)。

```
python3 selfplay.py play --engine <エンジン> --eval <評価関数のフォルダ> --fv <FV_SCALE> \
    --rule <normal|go-no-sen> --games 1000 --nodes 200000 --out results/xxx.jsonl [--cpus "0 1 2 3"]
python3 selfplay.py summary results/*.jsonl
```

`FV_SCALE` は、水匠5が24、AobaNNUEが40、つようら王11miniが24、NAGISA_V3.1が28。結果は1局1行の JSON。途中で止めても、同じコマンドで続きから再開できる。

## テスト

```
python3 -m unittest discover -s tests -v
```

`cshogi`、g++、Chrome(無ければ該当のテストは飛ばす)が要る。内容は `tests/test_go_no_sen_judge.py` の冒頭に書いてある。

## 体験アプリ

`play/web/index.html` をブラウザで開く(サーバー不要。同じフォルダの `puzzles.js` が出題データ)。後の先が使える局面から始まり、使える手(光る駒)だけ指せる。使い方と出題の作り直しは `play/README.md`。
