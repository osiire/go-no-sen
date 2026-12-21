"""テストの固定データ fixtures.jsonl を作る(通常ルールの教師データ deps/ponkotsu から、後手が詰まされた局面を集める。公開リポジトリには教師データを含まないので、固定データを作り直すときだけ要る)。

    python3 tests/make_fixtures.py

先手番で点が +2000 以上の局面(deps/ponkotsu の最初の 600 万件)から、先手の詰ませる手で後手が詰んだ局面を作り、
別実装(reference_go_no_sen.py)で判定して、次の組を保存する(各カテゴリのsfenと期待値)。
  win / lose        : 後手が勝てる / 勝てない(無作為)
  pawn_drop_only    : 打ち歩詰めを許すと勝てるが、反則とすると勝てない局面(期待値 False)
  king_move_only    : 玉を動かせるなら勝てるが、動かせないので勝てない局面(期待値 False)
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import cshogi
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reference_go_no_sen as R

ROOT = HERE.parent


def mates(sfen):
    b = cshogi.Board(sfen)
    out = []
    for m in list(b.legal_moves):
        b.push(m)
        if b.is_check() and not any(True for _ in b.legal_moves):
            out.append(b.sfen())
        b.pop()
    return out


def build_judges(tmp):
    """修正版の審判と、打ち歩詰めを許す版・玉を動かせる版(候補を絞るためだけに使う)を作る。"""
    import subprocess
    fixed = (ROOT / "bonus.h").read_text()
    pawn = "        if (!escape && g.from < 0 && g.piece == P && g.to + 9 == sk) return false;\n"
    king = "        if (g.from >= 0 && g.piece == K) return false;  // 後手玉は詰んでいるので動かせない\n"
    assert pawn in fixed and king in fixed
    exes = {}
    for name, text in (("fixed", fixed), ("pawn", fixed.replace(pawn, "")), ("king", fixed.replace(king, ""))):
        d = tmp / name
        d.mkdir()
        (d / "bonus.h").write_text(text)
        exes[name] = d / "judge"
        subprocess.run(["g++", "-O2", "-std=c++17", "-I", str(d), "-o", str(exes[name]), str(HERE / "go_no_sen_judge.cpp")], check=True)
    return exes


def run_judge(exe, sfens):
    import os
    import subprocess
    r = subprocess.run([str(exe)], input="\n".join(sfens) + "\n", capture_output=True, text=True, check=True,
                       env=dict(os.environ, BONUS_RULE="go-no-sen"))
    return [int(x) for x in r.stdout.split()]


if __name__ == "__main__":
    import tempfile
    a = np.memmap(ROOT / "deps/ponkotsu/ponkotsu_WCSC36_001.bin", dtype=cshogi.PackedSfenValue, mode="r")
    part = np.array(a[:6_000_000])
    b = cshogi.Board()
    pos = set()
    for r in part[part["score"] >= 2000]:
        b.set_psfen(r["sfen"])
        if b.turn == cshogi.BLACK:
            pos.add(b.sfen())
    with Pool(8) as pool:
        flat = [s for m in pool.map(mates, sorted(pos), chunksize=500) for s in m]
    with tempfile.TemporaryDirectory() as tmp:
        ex = build_judges(Path(tmp))
        fx, pw, kg = (run_judge(ex[k], flat) for k in ("fixed", "pawn", "king"))
    rng = random.Random(20261221)
    win = [s for s, x in zip(flat, fx) if x]
    lose = [s for s, x in zip(flat, fx) if not x]
    out = {"win": rng.sample(win, 60), "lose": rng.sample(lose, 60),
           "pawn_drop_only": [s for s, x, p in zip(flat, fx, pw) if p and not x][:60],
           "king_move_only": [s for s, x, k in zip(flat, fx, kg) if k and not x][:60]}
    # 別実装でも同じ期待値になることを確かめてから保存する(遅いので並列)
    with Pool(8) as pool:
        for k, v in out.items():
            ref = pool.map(R.judge, v, chunksize=4)
            assert ref == [k == "win"] * len(v), (k, [s for s, r in zip(v, ref) if r != (k == "win")][:2])
    with open(HERE / "fixtures.jsonl", "w") as f:
        for k, v in out.items():
            for s in v:
                f.write(json.dumps({"kind": k, "sfen": s, "gote_wins": k == "win"}) + "\n")
    print({k: len(v) for k, v in out.items()}, "詰ませ方", len(flat), "後手が勝てる", len(win))
