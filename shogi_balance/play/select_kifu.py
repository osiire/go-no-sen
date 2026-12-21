"""自己対局の結果(selfplay.py の jsonl)から、終盤まで評価値が偏らない棋譜を、先手勝ち・後手勝ちそれぞれ選ぶ。
  python3 select_kifu.py <自己対局の結果.jsonl> data/kifu_pick.json [件数=20]
- 評価値は先手から見た値に直す。序盤8手(openings.txt)には評価値がない。
- 条件: 80手以上、投了で終わった勝負あり、終局前の40手を除いて |評価値| が300以内。
- 序盤8手が同じ棋譜は1局だけ。残りは「終局前40手を除いた |評価値| の平均」が小さい順。
"""
import json
import sys

K, TH, MIN_PLIES, OPENING = 40, 300, 80, 8


def score(t):
    if t.startswith("m"):
        return 30000 if int(t[1:]) > 0 else -30000
    return int(t)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    want = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    cands = []
    for line in open(src):
        r = json.loads(line)
        if r["winner"] not in (0, 1) or r["reason"] != "resign":
            continue
        m, s = r["moves"].split(), r["scores"].split()
        sen = [score(t) if i % 2 == 0 else -score(t) for i, t in enumerate(s)]  # 先手から見た値
        body = sen[:-K]
        if not body or len(m) < MIN_PLIES or max(abs(x) for x in body) > TH:
            continue
        cands.append({"game": r["game"], "winner": r["winner"], "plies": len(m), "moves": m,
                      "scores": s, "mean": sum(abs(x) for x in body) / len(body)})
    out = []
    for w in (0, 1):
        seen, n = set(), 0
        for c in sorted((c for c in cands if c["winner"] == w), key=lambda c: c["mean"]):
            op = " ".join(c["moves"][:OPENING])
            if op in seen:
                continue
            seen.add(op)
            out.append({"game": c["game"], "winner": w, "plies": c["plies"],
                        "moves": " ".join(c["moves"]), "scores": " ".join(c["scores"])})
            n += 1
            if n == want:
                break
        print(["先手勝ち", "後手勝ち"][w], "候補", sum(1 for c in cands if c["winner"] == w), "選択", n)
    json.dump(out, open(dst, "w"), ensure_ascii=False, indent=0)


main()
