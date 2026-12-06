# やねうら王 9.96git 用パッチ(後の先ルール + つようら王の出口2つ)

- ベース: YaneuraOu https://github.com/yaneurao/YaneuraOu の `e2cc021`(9.96git、2026-11-28、"Clarify qsearch mate detection comments")。
- 形式: `git format-patch`。リポジトリの直下で `git am patches/yaneuraou-996git/*.patch`(または `patch -p1 < 各パッチ`)。
  - 0001: 後の先ルール(`source/bonus.h` の追加と、探索の変更)。実行時に環境変数 `BONUS_RULE=normal|case2` で選ぶ。
  - 0002: SFNN の層の組を「進行度 × 手番の色」で選ぶ(`kLayerStacks = LayerStacks * 2`)。元の nn.bin は `learn/sfnn_two_heads.py` で変換する。`eval` コマンドで静的評価を出す。
- ビルド: `./build_tuyo_2h.sh`(`YANEURAOU_EDITION=SFNN_ka2_4096_8_64_progress8`)。
- 作者表記は仮(`osiire <noreply@example.invalid>`)。公開時に `git rebase --exec 'git commit --amend --reset-author --no-edit'` などで書き換える。
- やねうら王本体は GPLv3。つようら王11mini の評価関数は MIT(やねうら王プロジェクト)。
