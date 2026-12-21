"""後の先ルール(後手が詰まされたあと、後手が王手放置の1手を玉以外の駒で指して先手を詰ませれば後手の勝ち)の、
bonus.h とは別の素直な全探索の実装。テストの照合用。

    judge(sfen, allow_king=False, pawn_drop_mate_illegal=True) -> 後手が勝てるなら True

sfen は後手番で、後手が詰まされている局面(王手がかかっていて、合法手がない)。
  - 後手の手は、王手を無視して指す。玉は動かせない(allow_king=True にすると動かせる版)。
  - 後手の手の後、先手玉が(後手玉以外の駒に)王手されていて、先手に王手を外す手がなければ後手の勝ち。
  - 先手は、後手玉を取って王手を外すことはできない。
  - 後手が歩を打って先手玉を詰ませるのは反則(pawn_drop_mate_illegal=False にすると許す版)。
"""
GOLD = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, 0)]
ORTH = [(-1, 0), (1, 0), (0, -1), (0, 1)]
DIAG = [(-1, -1), (-1, 1), (1, -1), (1, 1)]


def steps(p):  # 先手基準の (dr, df, 走り)
    g = [(r, f, 0) for r, f in GOLD]
    return {"P": [(-1, 0, 0)], "L": [(-1, 0, 1)], "N": [(-2, -1, 0), (-2, 1, 0)],
            "S": [(-1, 0, 0)] + [(r, f, 0) for r, f in DIAG],
            "G": g, "+P": g, "+L": g, "+N": g, "+S": g, "K": [(r, f, 0) for r, f in ORTH + DIAG],
            "B": [(r, f, 1) for r, f in DIAG], "R": [(r, f, 1) for r, f in ORTH],
            "+B": [(r, f, 1) for r, f in DIAG] + [(r, f, 0) for r, f in ORTH],
            "+R": [(r, f, 1) for r, f in ORTH] + [(r, f, 0) for r, f in DIAG]}[p]


def parse(sfen):
    pos, _, hands, _ = sfen.split()
    bd, hand = {}, [{}, {}]
    for r, row in enumerate(pos.split("/")):
        c, pro = 0, ""
        for ch in row:
            if ch == "+":
                pro = "+"
            elif ch.isdigit():
                c += int(ch)
            else:
                bd[(r, c)] = (0 if ch.isupper() else 1, pro + ch.upper())
                c += 1
                pro = ""
    n = ""
    for ch in hands.replace("-", ""):
        if ch.isdigit():
            n += ch
        else:
            hand[0 if ch.isupper() else 1][ch.upper()] = int(n or 1)
            n = ""
    return bd, hand


def targets(bd, sq):
    c, p = bd[sq]
    s = 1 if c == 0 else -1
    for dr, df, run in steps(p):
        r, f = sq[0] + dr * s, sq[1] + df
        while 0 <= r < 9 and 0 <= f < 9:
            o = bd.get((r, f))
            if o is None or o[0] != c:
                yield (r, f)
            if o is not None or not run:
                break
            r += dr * s
            f += df


def attackers(bd, sq, c):
    return [a for a, (cc, _) in bd.items() if cc == c and sq in targets(bd, a)]


def moves(bd, hand, c):
    """色 c の手(王手放置を気にしない)。(動かした後の盤, 元の升, 先の升, 打った駒) を返す。"""
    rel = lambda r: r if c == 0 else 8 - r
    for a, (cc, p) in list(bd.items()):
        if cc != c:
            continue
        for t in targets(bd, a):
            dead = (p in ("P", "L") and rel(t[0]) == 0) or (p == "N" and rel(t[0]) <= 1)
            opts = [] if dead else [p]
            if p in ("P", "L", "N", "S", "B", "R") and (rel(a[0]) <= 2 or rel(t[0]) <= 2):
                opts.append("+" + p)
            for q in opts:
                nb = dict(bd)
                del nb[a]
                nb[t] = (c, q)
                yield nb, a, t, None
    for p, n in hand[c].items():
        if not n:
            continue
        for r in range(9):
            if (p in ("P", "L") and rel(r) == 0) or (p == "N" and rel(r) <= 1):
                continue
            for f in range(9):
                if (r, f) in bd or (p == "P" and any(bd.get((x, f)) == (c, "P") for x in range(9))):
                    continue
                nb = dict(bd)
                nb[(r, f)] = (c, p)
                yield nb, None, (r, f), p


def king(bd, c):
    return next((a for a, v in bd.items() if v == (c, "K")), None)


def judge(sfen, allow_king=False, pawn_drop_mate_illegal=True):
    bd, hand = parse(sfen)
    sk = king(bd, 0)
    for nb, a, t, drop in moves(bd, hand, 1):
        if not allow_king and a is not None and bd[a][1] == "K":
            continue
        gk = king(nb, 1)
        # 先手玉に王手をかけているのが、後手玉以外の駒か(玉を動かす版では、動かした後の玉を除く)
        if not [x for x in attackers(nb, sk, 1) if x != gk]:
            continue
        h = [dict(hand[0]), dict(hand[1])]
        if drop:
            h[1][drop] -= 1
        elif t in bd and bd[t][1] != "K":
            p = bd[t][1].lstrip("+")
            h[1][p] = h[1].get(p, 0) + 1
        escape = False
        for z, _, t2, _ in moves(nb, h, 0):
            if t2 == gk:  # 後手玉を取って王手を外すことはできない
                continue
            if not attackers(z, king(z, 0), 1):
                escape = True
                break
        if escape:
            continue
        if pawn_drop_mate_illegal and drop == "P" and (t[0] + 1, t[1]) == sk:
            continue
        return True
    return False
