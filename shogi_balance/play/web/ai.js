// AI対局: 後の先パッチ入りのやねうら王(WASM)に、通常の指し手だけを考えさせる。特典の手順は index.html が判定する。
"use strict";
// nodes: 読みの量 / multipv: 候補手の数 / temp: 大きいほど悪い手も選ぶ / cut: 最善よりこれ以上悪い手は選ばない(評価値)
const LEVELS = {
  beginner: {name: "入門", nodes: 500, multipv: 12, temp: 600, cut: 1500},
  novice: {name: "初級", nodes: 2000, multipv: 8, temp: 200, cut: 600},
  expert: {name: "上級", nodes: 20000, multipv: 1, temp: 0, cut: 0},
};
// GitHub Pages のようにヘッダーを指定できないサーバーでは、サービスワーカーで COOP/COEP を足して1回だけ読み直す
if (!self.crossOriginIsolated && self.isSecureContext && navigator.serviceWorker && !sessionStorage.getItem("coi")) {
  navigator.serviceWorker.register("coi-sw.js").then(() => navigator.serviceWorker.ready)
    .then(() => { sessionStorage.setItem("coi", "1"); location.reload(); }).catch(e => console.log("coi-sw: " + e));
}
const Engine = (() => {
  let loading = null, engine = null, waiter = null, lines = [], queue = Promise.resolve();
  const until = key => new Promise((res, rej) => {
    const timer = setTimeout(() => { waiter = null; rej(new Error("エンジンが応答しません")); }, 30000);
    waiter = {key, res: l => { clearTimeout(timer); res(l); }};
  });
  function send(cmd, key) { const p = key ? until(key) : null; engine.postMessage(cmd); return p; }
  async function start() {
    if (!self.crossOriginIsolated) throw new Error("AI対局は、ファイルを直接開くと使えません。play/serve.py を実行して開いてください");
    await new Promise((res, rej) => {
      const s = document.createElement("script"); s.src = "engine/yaneuraou.js"; s.onload = res;
      s.onerror = () => rej(new Error("エンジンがありません。play/setup_engine.sh を実行してください"));
      document.head.appendChild(s);
    });
    const file = async name => { const r = await fetch("engine/" + name); if (!r.ok) throw new Error(name + " がありません"); return new Uint8Array(await r.arrayBuffer()); };
    const [nn, progress] = await Promise.all([file("nn.bin"), file("progress.bin")]);
    engine = await YaneuraOu_GoNoSen();
    engine.addMessageListener(l => { lines.push(l); if (waiter && l.startsWith(waiter.key)) { const w = waiter; waiter = null; w.res(l); } });
    engine.FS.mkdir("/eval"); engine.FS.writeFile("/eval/nn.bin", nn); engine.FS.writeFile("/eval/progress.bin", progress);
    await send("usi", "usiok");
    for (const o of ["EvalDir value /eval", "FV_SCALE value 24", "BookFile value no_book", "Threads value 1", "USI_Hash value 16"]) send("setoption name " + o);
    await send("isready", "readyok");
  }
  const load = () => loading || (loading = start().catch(e => { loading = null; throw e; }));
  // moves: base の局面からの USI の指し手(base は "startpos" か "sfen …")。戻り値は {best, list: [{move, score}]}
  async function think(moves, level, base = "startpos") {
    await load();
    send("setoption name MultiPV value " + level.multipv);
    send("position " + base + (moves.length ? " moves " + moves.join(" ") : ""));
    lines = [];
    const best = (await send("go nodes " + level.nodes, "bestmove")).split(" ")[1];
    const found = {};
    for (const l of lines) {
      const w = l.split(" "), s = w.indexOf("score"), pv = w.indexOf("pv"), k = w.indexOf("multipv");
      if (w[0] !== "info" || s < 0 || pv < 0) continue;
      const v = +w[s + 2], mate = w[s + 1] === "mate";
      found[k < 0 ? 1 : w[k + 1]] = {move: w[pv + 1], score: mate ? (v < 0 || w[s + 2].startsWith("-") ? -30000 : 30000) : v};
    }
    return {best, list: Object.values(found)};
  }
  // 探索は1つずつ(指し直しで前の探索が残っていても混ざらないように)
  const search = (moves, level, base) => (queue = queue.catch(() => {}).then(() => think(moves, level, base)));
  return {load, search};
})();
// 候補手から、評価値が高いほど選ばれやすいように1手を選ぶ。詰みや大差は ±3000 にそろえる(弱いレベルは詰みを逃すことがある)
function chooseMove(result, level) {
  if (!level.temp || !result.list.length) return result.best;
  const clamp = v => Math.max(-3000, Math.min(3000, v));
  const top = Math.max(...result.list.map(c => clamp(c.score)));
  const cands = result.list.filter(c => top - clamp(c.score) <= level.cut);
  const weights = cands.map(c => Math.exp((clamp(c.score) - top) / level.temp));
  let r = Math.random() * weights.reduce((a, b) => a + b, 0);
  for (let i = 0; i < cands.length; i++) if ((r -= weights[i]) <= 0) return cands[i].move;
  return result.best;
}
