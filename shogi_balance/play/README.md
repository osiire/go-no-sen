# 後の先ルール体験アプリ

設計は `docs/go-no-sen-trainer-design.md`。後の先が使える局面から始めて、使える手だけ指せる体験ページ。

## 遊ぶ
1. ファイルマネージャーで `shogi_balance/play/web/` を開く。
2. `index.html` を**ダブルクリック**する(ブラウザで開く。サーバーも準備も不要)。同じフォルダの `puzzles.js` が出題データなので、2つのファイルは動かさない。
3. ダブルクリックで開かないときは、ターミナルで `xdg-open shogi_balance/play/web/index.html`。

公開するときは、`web/` の2ファイル(`index.html`、`puzzles.js`)を同じ場所に置くだけ。

## 指し方
- 動かしたい駒を1回クリックして選び、行き先のマスを1回クリックする(ダブルクリックは不要)。
- 持ち駒を打つときは、持ち駒を1回クリックして選び、打つマスを1回クリックする。
- 成れるときは、「成る」「成らない」のボタンが出る。
- 光っている駒が、後の先が使える手を指せる駒。
- 棋譜は盤の右(狭い画面では下)に出る。棋譜の手をクリックするか ←→ キーで、過去の局面を見られる(盤は操作できない)。「ここから指し直す」でその局面からやり直し、「現在に戻る」で元に戻る。

## 出題の作り直し
1. `cd shogi_balance && g++ -O2 -std=c++17 -o work/bonus_check play/bonus_check.cpp`(特典判定の高速版。`bonus.h` を使う)
2. `deps/venv/bin/python -I play/gen_puzzles.py play/data/puzzles.json 3`(自己対局 `results/case2_*.jsonl` から。3プロセスで約3分。`taskset`・`nice` で軽くすること。生成ループが走っている間は負荷に注意)
3. `python3 play/build_web.py`(間引いて `web/puzzles.js` を作る)

## 中身
- `gen_puzzles.py`: 後手番(後手1手→先手が詰ます)と先手番(先手→後手→先手が詰ます)の出題を探索。木に「使える手」を入れる。特典の判定は C++ 版(`verify_bonus.py` の Python 版と13,141局面で一致を確認)。
- `build_web.py`: 先手番は使える1手目が15手を超える問題を除く。AIが選ぶ手は間引く。
- `web/index.html`: 盤・持ち駒・ヒント(使える手の駒が光る)・特典の場面。本筋は木で判定し、特典の場面だけ擬似合法手を生成(`verify_bonus.py` の移植)。
