"""2つのエンジンが、同じ局面・同じ評価関数・同じルールで、同じ探索をするかを確かめる(移植の検証用)。

    deps/venv/bin/python learn/check_same_search.py EXE_A EXE_B EVALDIR FV_SCALE POSITIONS [--n 200] [--nodes 20000] [--rules normal,case2]
- 1局面ごとに usinewgame+isready を送り、Threads=1・固定ノード数で go して、最後の info の点、ノード数、最善手を比べる。
  探索のコードが同じなら、3つとも全局面で一致する。ベースのバージョンが違うエンジンどうしでは、ノード数や点がずれることがある。
- POSITIONS: 1行1局面(sfen、| 以降は無視)。先頭から --n 個を、等間隔に取る。
"""
import argparse, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(exe, evaldir, fv, rule, sfens, nodes):
    p = subprocess.Popen([exe], cwd=ROOT / "work", env=dict(os.environ, BONUS_RULE=rule), text=True, bufsize=1,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    def send(s): p.stdin.write(s + "\n"); p.stdin.flush()
    def until(key):
        sc = nd = None
        for line in p.stdout:
            w = line.split()
            if not w: continue
            if w[0] == "info" and "score" in w:
                i = w.index("score"); sc = (w[i + 1], w[i + 2]); nd = int(w[w.index("nodes") + 1]) if "nodes" in w else None
            if w[0] == key: return w, sc, nd
        raise RuntimeError("engine exited")
    for c in ("usi", f"setoption name EvalDir value {evaldir}", f"setoption name FV_SCALE value {fv}", "setoption name BookFile value no_book",
              "setoption name Threads value 1", "setoption name USI_Hash value 64", "setoption name MaxMovesToDraw value 0", "isready"):
        send(c)
    until("readyok")
    out = []
    for s in sfens:
        send("usinewgame"); send("isready"); until("readyok")
        send("position sfen " + s); send(f"go nodes {nodes}")
        w, sc, nd = until("bestmove")
        out.append((sc, nd, w[1]))
    send("quit"); p.wait(timeout=10)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe_a"); ap.add_argument("exe_b"); ap.add_argument("evaldir"); ap.add_argument("fv"); ap.add_argument("positions")
    ap.add_argument("--n", type=int, default=200); ap.add_argument("--nodes", type=int, default=20000); ap.add_argument("--rules", default="normal,case2")
    ap.add_argument("--no-nodes", action="store_true", help="ノード数は比べない(--nodes 1 で、評価関数の読み込みと静的評価が同じかだけを見るとき)")
    a = ap.parse_args()
    lines = [l.split("|")[0].strip() for l in open(a.positions) if l.strip()]
    step = max(1, len(lines) // a.n); sfens = lines[::step][:a.n]
    bad = 0
    for rule in a.rules.split(","):
        ra = run(a.exe_a, a.evaldir, a.fv, rule, sfens, a.nodes)
        rb = run(a.exe_b, a.evaldir, a.fv, rule, sfens, a.nodes)
        same = [(x[0], x[2]) == (y[0], y[2]) if a.no_nodes else x == y for x, y in zip(ra, rb)]
        print(f"{rule}: {sum(same)}/{len(sfens)} 局面で、点・" + ("" if a.no_nodes else "ノード数・") + "最善手が全部一致")
        for s, x, y, ok in zip(sfens, ra, rb, same):
            if not ok and bad < 10: print("  不一致", s, x, y); bad += 1
main()
