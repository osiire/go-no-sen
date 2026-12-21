"""王手放置がある(玉を取れる形になる)対局用の、審判のための簡単な盤。
手が合法かどうかはエンジン側が判定する。ここでは手を進め、局面の鍵と王手を調べるだけ。"""

ORTH = [(-1, 0), (1, 0), (0, -1), (0, 1)]
DIAG = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
GOLD = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, 0)]
# (dr, df, 走り)。dr<0 が自分から見た前
MOVES = {
    "P": [(-1, 0, False)], "L": [(-1, 0, True)], "N": [(-2, -1, False), (-2, 1, False)],
    "S": [(-1, 0, False)] + [(*d, False) for d in DIAG],
    "B": [(*d, True) for d in DIAG], "R": [(*d, True) for d in ORTH],
    "K": [(*d, False) for d in ORTH + DIAG],
    "+B": [(*d, True) for d in DIAG] + [(*d, False) for d in ORTH],
    "+R": [(*d, True) for d in ORTH] + [(*d, False) for d in DIAG],
}
for name in ("G", "+P", "+L", "+N", "+S"):
    MOVES[name] = [(*d, False) for d in GOLD]


class Board:
    def __init__(self):
        self.sq = {}  # (段0-8, 左からの列0-8) -> (色, 駒)
        back = "LNSGKGSNL"
        for c in range(9):
            self.sq[0, c], self.sq[8, c] = (1, back[c]), (0, back[c])
            self.sq[2, c], self.sq[6, c] = (1, "P"), (0, "P")
        self.sq[1, 1], self.sq[1, 7] = (1, "R"), (1, "B")
        self.sq[7, 1], self.sq[7, 7] = (0, "B"), (0, "R")
        self.hand = [{}, {}]
        self.turn = 0

    @staticmethod
    def square(usi):
        return ord(usi[1]) - ord("a"), 9 - int(usi[0])

    def push_usi(self, usi):
        side = self.turn
        if usi[1] == "*":
            self.hand[side][usi[0]] -= 1
            self.sq[self.square(usi[2:4])] = (side, usi[0])
        else:
            src, dst = self.square(usi[:2]), self.square(usi[2:4])
            color, piece = self.sq.pop(src)
            assert color == side, usi
            if dst in self.sq:
                taken = self.sq[dst][1].lstrip("+")
                assert taken != "K", usi
                self.hand[side][taken] = self.hand[side].get(taken, 0) + 1
            self.sq[dst] = (side, "+" + piece if usi.endswith("+") else piece)
        self.turn ^= 1

    def king_attacked(self, color):
        """color の玉に相手の駒が利いているか"""
        king = next(k for k, v in self.sq.items() if v == (color, "K"))
        for (r, c), (owner, piece) in self.sq.items():
            if owner == color:
                continue
            sign = 1 if owner == 0 else -1
            for dr, dc, slide in MOVES[piece]:
                y, x = r + dr * sign, c + dc * sign
                while 0 <= y < 9 and 0 <= x < 9:
                    if (y, x) == king:
                        return True
                    if (y, x) in self.sq or not slide:
                        break
                    y, x = y + dr * sign, x + dc * sign
        return False

    def is_check(self):
        return self.king_attacked(self.turn)

    def key(self):
        return (frozenset(self.sq.items()),
                tuple(tuple(sorted((p, n) for p, n in h.items() if n)) for h in self.hand), self.turn)
