# 後の先(ごのせん)ルール

## 体験アプリ(ブラウザで遊べます)
**https://osiire.github.io/go-no-sen/**

- **AIと対局**: 初手から、AI(入門・初級・上級)と指します。
- **ふたりで対局**: 1台の画面で交互に指します。
- **後の先ルールを体験**: 後の先が使える局面から始まり、使える手(光っている駒がヒント)だけ指せます。

手元で開くときは `python3 shogi_balance/play/serve.py`(AI対局はこの方法が必要。ふたりで対局と問題は [`index.html`](shogi_balance/play/web/index.html) を直接開いても遊べます)。使い方は [`shogi_balance/play/README.md`](shogi_balance/play/README.md) です。

1枚まとめ: [`docs/go-no-sen-summary.pdf`](docs/go-no-sen-summary.pdf)

## 1. 目的
後手に有利なルールを考案し、先後互角の戦いを実現したい。

## 2. 後の先ルールとは
基本は通常の将棋。ただし**後手が詰まされたときだけ**、先手が後手玉を取ったあと、後手が1手指し、**その手で先手玉を取る、または先手玉を詰ませれば後手の勝ち**、できなければ先手の勝ち。先手が詰まされたときは通常どおり先手の負け。武道の「後の先」(相手に先に攻めさせてから返して勝つ)から命名。

そもそも、後手が詰まされた時点で後手は先手より指した手が1手少なく、それが不公平の根源ではないか。それなら、後手玉が取られたあとに、先手玉も差し違えられるようにすればよいのではないか。この直感を元にしている。先手は先に手が指せる優位があるが、後手は最後に差し違えたら勝ちという優位を持つ。これらの特典同士がバランスすれば、将棋は不公平を解消できるのではないか。

仕様の全文: [`docs/go-no-sen-rule.md`](docs/go-no-sen-rule.md)

## 3. どうやってバランスが取れるか(仕組み)
- 先手は、後手玉を詰ませても、その直後に自玉を取り返される形が残っていれば勝ちきれない。先手は、**「詰ます」だけでなく「詰ませた後も自玉が安全か」まで読む**必要があるので、先手の勝ちが減る。
- 特典が実際に成立した対局は、各1000局のうち0〜1局しかなかった。効果の大部分は、特典が成立する形を**探索が避ける**という読みの変化として出ている。

## 4. ここまでの結果
やねうら王(9.96git)と NAGISA_V3.1 に、後の先ルールの判定を入れた。**評価関数は元のまま**で、後の先ルールを学んでいない。

同じ評価関数どうしの自己対局(1手20万ノード、同じ序盤を通常と後の先の両方で使用、各1000局)

| 評価関数 | ルール | 先手の 勝 / 敗 / 引き分け | 先手の勝率 |
|---|---|---|---|
| 水匠5 | 通常 | 557勝 416敗 27分 | 57.2% ±3.1 |
| | 後の先 | 478勝 502敗 20分 | **48.8%** ±3.1 |
| AobaNNUE | 通常 | 579勝 394敗 27分 | 59.5% ±3.1 |
| | 後の先 | 466勝 498敗 36分 | **48.3%** ±3.2 |
| つようら王11mini | 通常 | 571勝 398敗 31分 | 58.9% ±3.1 |
| | 後の先 | 467勝 500敗 33分 | **48.3%** ±3.1 |
| NAGISA_V3.1 | 通常 | 514勝 378敗 108分 | 57.6% ±3.2 |
| | 後の先 | 480勝 416敗 104分 | **53.6%** ±3.3 |

「先手の勝率」=引き分けを除き、勝負がついた対局のうち先手が勝った割合(幅は95%の範囲)。

分かったこと:
- 通常ルールでは、どの評価関数でも先手が57〜60%勝つ。
- **後の先ルールを入れるだけで、先手の勝率は通常の57〜60%から48〜54%に下がり、互角に近づいた**。評価関数は後の先ルールを知らないのに、4つとも同じ向きに効いた。

### 再現の方法
パッチは [`shogi_balance/patches/`](shogi_balance/patches/) にある(審判・探索・ビルドスクリプトの3本ずつ)。
- やねうら王 9.96git(`e2cc021`)用: [`shogi_balance/patches/yaneuraou-996git/`](shogi_balance/patches/yaneuraou-996git/)
- NAGISA_V3.1(タグ `nagisa-v3.1`)用: [`shogi_balance/patches/nagisa-v3.1-go-no-sen/`](shogi_balance/patches/nagisa-v3.1-go-no-sen/)

各フォルダの `build_auto.sh` を実行すると、ソースの取得からパッチ当て、ビルドまでを自動で行う(例: `shogi_balance/patches/yaneuraou-996git/build_auto.sh aoba`)。自己対局は `BONUS_RULE=normal|case2` で切り替える。

## 5. 今後の課題
- **後の先ルールを学んだ強い評価関数で、先手の勝率がどうなるか。**

## 実験コード
[`shogi_balance/`](shogi_balance/)(中身と使い方は [`shogi_balance/README.md`](shogi_balance/README.md))

## ライセンスと第三者の成果物
- このリポジトリは **GPL-3.0**([`LICENSE`](LICENSE))。Copyright (C) 2026 小笠原 <s.ogasawara8@gmail.com>
- [`shogi_balance/patches/`](shogi_balance/patches/) は、やねうら王(GPL-3.0)のソースに当てる差分です。実験で使った評価関数の重み(AobaNNUE、水匠5)は**含みません**。重みの利用条件は、それぞれの配布元で確認してください。
- [`shogi_balance/play/web/engine/`](shogi_balance/play/web/engine/) には、AI対局用のビルド済みファイルが入っています。
  - `yaneuraou.*`: やねうら王(GPL-3.0)に後の先ルールのパッチを当てた WASM 版。対応するソースは、上流のコミット `78b7d6e7` と [`shogi_balance/patches/yaneuraou-head-go-no-sen/`](shogi_balance/patches/yaneuraou-head-go-no-sen/)(ビルド方法を含む)です。
  - `nn.bin`、`progress.bin`: つようら王11mini(やねうら王プロジェクト、MIT License。[`LICENSE-tsuyoura.txt`](shogi_balance/play/LICENSE-tsuyoura.txt))。
- 体験アプリ([`shogi_balance/play/web/`](shogi_balance/play/web/))の出題は、後の先ルール入りエンジンの自己対局の局面から作りました。
