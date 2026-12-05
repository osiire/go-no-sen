"""自己対局のテキスト(work/<名前>/w*.txt)を、学習用の配列にする。

    python learn/convert.py <名前>   → work/<名前>_data/{board.u8,score.i32,result.i8,side.u8,split.u8}
board.u8 は前回と同じ95バイトの行(手番側を先手に正規化: 後手番なら盤を180度回して色を入れ替える)。
side.u8 は本当の手番(0=先手番, 1=後手番)。split.u8 は 0=学習 1=検証(局単位ではなく、局面のハッシュで約2%)。
"""
import sys
import zlib
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parents[1] / "work"
LETTERS = "PLNSGBRK"
CODE = {c: i + 1 for i, c in enumerate(LETTERS)}
PROMO = {"P": 9, "L": 10, "N": 11, "S": 12, "B": 13, "R": 14}


def parse(sfen):
    board_s, turn, hand_s = sfen.split()[:3]
    cells = []
    plus = False
    for ch in board_s:
        if ch == "/":
            continue
        if ch.isdigit():
            cells += [0] * int(ch)
        elif ch == "+":
            plus = True
        else:
            u = ch.upper()
            v = PROMO[u] if plus else CODE[u]
            cells.append(v + (14 if ch.islower() else 0))
            plus = False
    assert len(cells) == 81, sfen
    hands = [[0] * 7 for _ in range(2)]
    n = 0
    if hand_s != "-":
        for ch in hand_s:
            if ch.isdigit():
                n = n * 10 + int(ch)
            else:
                hands[int(ch.islower())][CODE[ch.upper()] - 1] += n or 1
                n = 0
    return cells, hands, turn == "w"


def main():
    name = sys.argv[1]
    out = WORK / f"{name}_data"
    out.mkdir(exist_ok=True)
    rows, score, result, side, split = [], [], [], [], []
    seen = 0
    for f in sorted((WORK / name).glob("w*.txt")):
        for line in open(f):
            bar = line.find("|")
            if bar < 0:
                continue
            seen += 1
            try:
                sc, res = line[bar + 1:].split("|")
                cells, hands, white = parse(line[:bar])
                sc, res = int(sc), int(res)
            except Exception:
                continue
            if white:
                cells = [0 if v == 0 else (v + 14 if v <= 14 else v - 14) for v in cells[::-1]]
                hands = hands[::-1]
            rows.append(np.array(cells + hands[0] + hands[1], np.uint8))
            score.append(sc)
            result.append(res)
            side.append(int(white))
            split.append(1 if zlib.crc32(line[:bar].encode()) % 50 == 0 else 0)
    np.stack(rows).tofile(out / "board.u8")
    np.array(score, np.int32).tofile(out / "score.i32")
    np.array(result, np.int8).tofile(out / "result.i8")
    np.array(side, np.uint8).tofile(out / "side.u8")
    np.array(split, np.uint8).tofile(out / "split.u8")
    r = np.array(result)
    dropped = seen - len(rows)
    print(f"{len(rows)} positions; white to move {np.mean(side):.3f}; result -1/0/1/2: "
          f"{[int((r == k).sum()) for k in (-1, 0, 1, 2)]}; validation {np.mean(split):.3f}; dropped lines {dropped}", flush=True)
    if dropped:  # 読めなかった行がある(通常は0)。呼び出し側で再試行させる
        sys.exit(3)


if __name__ == "__main__":
    main()
