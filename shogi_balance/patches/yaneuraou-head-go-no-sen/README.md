# やねうら王 HEAD 用の後の先ルールパッチ(ブラウザ版 AI 用)

- ベース: [YaneuraOu](https://github.com/yaneurao/YaneuraOu) の `78b7d6e7`(2026-12-16、GPL-3.0)。

      git clone https://github.com/yaneurao/YaneuraOu port && cd port
      git checkout 78b7d6e7 && git am <このフォルダ>/000*.patch
- 0001 は審判 `source/bonus.h`。0002 は探索側(9.96git 版の 0002 の移植)に加えて、手数上限の分岐(`search`・`qsearch`)でも特典を見るようにし、ビルド時に既定のルールを指定できる `BONUS_RULE_DEFAULT` を足した。上流への PR 用の整理(コンパイル時フラグ、USI オプション化、case1 の削除)はしていない。

## WASM ビルド(つようら王11mini 用)
パッチを当てた木を `<作業フォルダ>/port` に置き、空の `<作業フォルダ>/out` を作って実行する。

    docker run --rm -v <作業フォルダ>:/w -v "$PWD/build_wasm.sh":/build_wasm.sh emscripten/emsdk:3.1.43 sh /build_wasm.sh $(id -u):$(id -g)

- 出力: `yaneuraou.js`、`yaneuraou.wasm`(約890KB)、`yaneuraou.worker.js`。
- 評価関数は埋め込まない。`nn.bin` と `progress.bin` を読み込んで `FS` に書き、`EvalDir` と `FV_SCALE=24` を指定する。
- スレッドを使うので、COOP/COEP ヘッダーが要る(`file://` では動かない)。ヘッダーを指定できないサーバー(GitHub Pages)では `play/web/coi-sw.js` をサービスワーカーに登録して再読み込みする。
- スマホ向けに、`build_wasm.sh` でスレッドのプールを32本から4本、スタックを64MBから8MB、初期メモリを64MBに減らしている。

## 確認した結果(2026-12-20、Chrome ヘッドレスと g++ 15、AVX2)
- ルール off: パッチなしの HEAD と、200局面(2万ノード)で点・ノード数・最善手が一致。
- 後の先: 詰み局面300(後手勝ち150、先手勝ち150)の判定が、ネイティブ版と WASM 版の両方で `verify_bonus.py` と一致。
- WASM とネイティブの探索は、100局面で点・ノード数・最善手が一致。WASM の速さは毎秒約20万ノード(1スレッド)。
- 手数上限の分岐は、テストしていない。
