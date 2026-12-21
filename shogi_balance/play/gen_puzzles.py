"""後の先ルール体験アプリの出題を作る(事前生成)。

  python3 play/gen_puzzles.py <出力.json> <プロセス数> <自己対局の結果.jsonl> [...]

自己対局(selfplay.py の結果。moves を持つもの)で、先手が勝った対局のうち、最後に後手が詰まされた対局の終盤から、
  後手番 k=2: 後手の1手 -> 先手が詰ます1手 -> 特典で後手が勝つ
  先手番 k=3: 先手の1手 -> 後手の1手 -> 先手が詰ます1手 -> 特典で後手が勝つ(k=2の局面の1手前)
を探索する。審判は bonus.h(tests/go_no_sen_judge.cpp から作る work/go_no_sen_judge)。
木: {手: 子の木}。詰み(特典成功)に着いた手は 1。
  g++ -O2 -std=c++17 -I . -o work/go_no_sen_judge tests/go_no_sen_judge.cpp
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import cshogi  # noqa: E402

TAIL = 14  # 終局前の何局面を見るか
CACHE = {}


def mated(b):
    return b.is_check() and not list(b.legal_moves)


CHECKER = None


def terminal_ok(b):
    """詰みの局面で、特典が成功するか。C++ の審判(bonus.h)を呼ぶ。"""
    global CHECKER
    sf = b.sfen()
    if sf not in CACHE:
        if CHECKER is None:
            import os
            import subprocess
            CHECKER = subprocess.Popen([str(ROOT / "work/go_no_sen_judge")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       text=True, env=dict(os.environ, BONUS_RULE="go-no-sen"))
        CHECKER.stdin.write(sf + "\n"); CHECKER.stdin.flush()
        CACHE[sf] = CHECKER.stdout.readline().strip() == "1"
    return CACHE[sf]


def gote_tree(b):
    """後手番の局面 b から k=2 の木。b 自体が詰みで特典成功なら 1。"""
    if mated(b):
        return 1 if terminal_ok(b) else None
    tree = {}
    for g in list(b.legal_moves):
        b1 = b.copy(); b1.push(g)
        if not b1.mate_move_in_1ply():  # 先手に1手詰めがなければ飛ばす(速度のため)
            continue
        sub = {}
        for s in list(b1.legal_moves):
            b2 = b1.copy(); b2.push(s)
            if b2.turn == 1 and mated(b2) and terminal_ok(b2):
                sub[cshogi.move_to_usi(s)] = 1
        if sub:
            tree[cshogi.move_to_usi(g)] = sub
    return tree or None


def sente_tree(b):
    tree = {}
    for s in list(b.legal_moves):
        b1 = b.copy(); b1.push(s)
        sub = gote_tree(b1)
        if sub:
            tree[cshogi.move_to_usi(s)] = sub
    return tree or None


def work(args):
    gi, moves = args
    b = cshogi.Board()
    states = []
    for u in moves:
        states.append(b.sfen()); b.push_usi(u)
    out = []
    for i in range(len(states) - TAIL, len(states)):
        if i < 1 or states[i].split()[1] != "w":
            continue
        b.set_sfen(states[i])
        t = gote_tree(b)
        if not t or t == 1:
            continue
        out.append({"id": f"g{gi}-{i}", "side": "gote", "sfen": states[i], "tree": t, "ply": i})
        b.set_sfen(states[i - 1])
        t1 = sente_tree(b)
        if t1:
            out.append({"id": f"s{gi}-{i - 1}", "side": "sente", "sfen": states[i - 1], "tree": t1, "ply": i - 1})
        break  # 1局から1問(近い重複を避ける)
    return out


def main():
    out_path, n, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    games = []
    for f in files:
        for line in open(f):
            d = json.loads(line)
            if d["winner"] != 0 or not d.get("moves"):
                continue
            b = cshogi.Board()
            for u in d["moves"].split():
                b.push_usi(u)
            if mated(b) and b.turn == 1:  # 最後に後手が詰まされた対局だけ
                games.append(d["moves"].split())
    with Pool(n) as p:
        res = []
        for k, r in enumerate(p.imap_unordered(work, list(enumerate(games)), chunksize=4)):
            res += r
            if k % 50 == 0:
                print(k, len(games), len(res), flush=True)
    seen, uniq = set(), []
    for r in res:
        if r["sfen"] not in seen:
            seen.add(r["sfen"]); uniq.append(r)
    random.Random(1).shuffle(uniq)
    json.dump(uniq, open(out_path, "w"), ensure_ascii=False, separators=(",", ":"))
    print("puzzles", len(uniq), {s: sum(1 for r in uniq if r["side"] == s) for s in ("gote", "sente")})


if __name__ == "__main__":
    main()
