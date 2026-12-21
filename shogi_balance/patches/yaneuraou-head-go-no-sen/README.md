# やねうら王 HEAD 用の後の先ルールパッチ(ブラウザ版 AI 用)

- ベース: [YaneuraOu](https://github.com/yaneurao/YaneuraOu) の `78b7d6e7`(2026-12-16、GPL-3.0)。

      git clone https://github.com/yaneurao/YaneuraOu port && cd port
      git checkout 78b7d6e7 && git am <このフォルダ>/000*.patch
- 0001 は審判 `source/bonus.h`(ビルド時に既定のルールを指定できる `BONUS_RULE_DEFAULT` つき)。0002 は探索側(9.96git 版の 0002 の移植)に加えて、手数上限の分岐(`search`・`qsearch`)でも特典を見るようにした。上流への PR 用の整理(コンパイル時フラグ、USI オプション化)はしていない。
- ルールは `BONUS_RULE=normal|go-no-sen`。WASM 版は環境変数を渡せないので、`build_wasm.sh` が `-DBONUS_RULE_DEFAULT=1`(後の先)でビルドする。
- 最初に公開した版(初期版)用のパッチは [`../../shoki/patches/yaneuraou-head-go-no-sen/`](../../shoki/patches/yaneuraou-head-go-no-sen/)。

## WASM ビルド(つようら王11mini 用)
パッチを当てた木を `<作業フォルダ>/port` に置き、空の `<作業フォルダ>/out` を作って実行する。

    docker run --rm -v <作業フォルダ>:/w -v "$PWD/build_wasm.sh":/build_wasm.sh emscripten/emsdk:3.1.43 sh /build_wasm.sh $(id -u):$(id -g)

- 出力: `yaneuraou.js`、`yaneuraou.wasm`(約890KB)、`yaneuraou.worker.js`。
- 評価関数は埋め込まない。`nn.bin` と `progress.bin` を読み込んで `FS` に書き、`EvalDir` と `FV_SCALE=24` を指定する。
- スレッドを使うので、COOP/COEP ヘッダーが要る(`file://` では動かない)。ヘッダーを指定できないサーバー(GitHub Pages)では `play/web/coi-sw.js` をサービスワーカーに登録して再読み込みする。
- スマホ向けに、`build_wasm.sh` でスレッドのプールを32本から4本、スタックを64MBから8MB、初期メモリを64MBに減らしている。

## 確認した結果(2026-12-21、Chrome ヘッドレスと g++、AVX2)
- WASM 版の判定: 詰まされた後手の局面60(後手が勝てる25、勝てない15、打ち歩詰め・玉の動きだけが絡む20)で、`bestmove win` / `resign` が期待どおり(`tests/test_wasm_engine.py`)。
- 評価関数と探索のコードは、9.96git 版と同じ作りで、通常ルール(`BONUS_RULE` 未設定)ではパッチなしと同じ動きになるはず。ただし、HEAD 版の通常ルールの一致は、この版では確認していない(初期版では200局面で一致を確認した)。
- 手数上限の分岐は、テストしていない。
