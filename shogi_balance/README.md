# shogi_balance

後の先ルール(後手が詰まされたあと、先手が後手玉を取り、後手・先手・後手が1手ずつ指す。最後の後手の手で先手玉を取れれば後手の勝ち)を、将棋エンジンに入れて自己対局させる道具と、ルールを体験できるブラウザアプリ。ルールの全文は `../docs/go-no-sen-rule.md`。

## 中身

| パス | 役割 |
|---|---|
| `bonus.h` | 審判。玉が盤から消えた後も指せる小さな盤で、特典の成否を判定する。環境変数 `BONUS_RULE=normal\|case2` でルールを選ぶ(`case2` が後の先) |
| `patches/yaneuraou-996git/` | やねうら王 9.96git に審判と探索の修正を入れるパッチとビルドスクリプト |
| `patches/nagisa-v3.1-go-no-sen/` | NAGISA_V3.1 用の同じパッチ |
| `build_996pure.sh` | 9.96git に上のパッチを当ててビルドする(評価関数は元のまま) |
| `match.py` | 同じエンジンどうしの自己対局と集計 |
| `loose_board.py` | `match.py` が使う簡易盤(玉が取られる対局の審判用) |
| `openings.txt` | 自己対局の開始局面(序盤8手) |
| `run.sh` | 通常ルールと後の先を、1手2万・20万ノードで各1000局まわす |
| `verify_bonus.py` | 特典の判定を全探索で書いた別実装。`bonus.h` との照合と、体験アプリの出題づくりで使う |
| `play/` | 体験アプリ |

## 自己対局を再現する

1. エンジンを作る。`patches/yaneuraou-996git/build_auto.sh <suisho5|aoba|tuyoura>`(NAGISA は `patches/nagisa-v3.1-go-no-sen/build_auto.sh`)が、ソースの取得、パッチ当て、ビルドまで全部行う。手で行う場合は、各 `patches/*/README.md` を参照。手軽には `./build_996pure.sh <エディション> <出力名>`(エディション例: 水匠5 は `YANEURAOU_ENGINE_NNUE`)。やねうら王のソースを `deps/yaneuraou_dl/YaneuraOu/` に置いておく。
2. 自己対局する。`work/yo_bonus` にエンジン、`deps/suisho5` に評価関数、`deps/venv` に Python(`cshogi` が必要)を用意し、次を実行する。

```
python match.py openings                      # 開始局面を作る(同梱の openings.txt があれば不要)
python match.py play <normal|case2> <局数> <1手のノード数>
python match.py summary                       # 集計
```

`run.sh` は上をまとめて回す。結果は `results/` に出る。

## 体験アプリ

`play/web/index.html` をブラウザで開く(サーバー不要。同じフォルダの `puzzles.js` が出題データ)。後の先が使える局面から始まり、使える手(光る駒)だけ指せる。使い方と出題の作り直しは `play/README.md`。
