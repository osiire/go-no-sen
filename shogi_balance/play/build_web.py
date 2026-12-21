"""data/puzzles.json を web/puzzles.js に変換する(間引きあり)。
  python3 build_web.py
- 先手番: 使える1手目が MAX_FIRST 手を超える問題(どの手でも成立する退屈な問題)は除く。
- AIが選ぶ手(後手番の詰ます手、先手番の後手の応手)は少数に間引く。ユーザーが選ぶ手は全部残す。
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_FIRST = 15
KEEP_AI = 3
rng = random.Random(7)


def thin(d, n):
    keys = sorted(d)
    rng.shuffle(keys)
    return {k: d[k] for k in keys[:n]}


def leaves(t):
    return 1 if t == 1 else sum(leaves(v) for v in t.values())


out = []
for p in json.load(open(HERE / "data/puzzles.json")):
    t = p["tree"]
    if p["side"] == "gote":
        # 後手(ユーザー) -> 先手(AI)の詰ます手: 1つだけ
        p["tree"] = {g: (thin(sub, 1) if sub != 1 else 1) for g, sub in t.items()}
    else:
        if len(t) > MAX_FIRST:
            continue
        # 先手(ユーザー) -> 後手(AI) -> 先手(ユーザー、全部残す)
        p["tree"] = {s1: (thin(sub, KEEP_AI) if sub != 1 else 1) for s1, sub in t.items()}
    out.append(p)
(HERE / "web/puzzles.js").write_text("const PUZZLES=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
n = {s: sum(1 for p in out if p["side"] == s) for s in ("gote", "sente")}
print(len(out), n, (HERE / "web/puzzles.js").stat().st_size, "bytes")
