"""後の先ルールの独立した審判(docs/go-no-sen-rule.md v0.2 を素直に全探索で書いたもの)。
bonus.h とは別の実装。ランダムな「後手が詰まされた局面」を作り、
  (1) この審判の判定 と (2) 実エンジン(yo_v900_aoba_2h, BONUS_RULE=case2)の判定(win/resign)
を突き合わせる。

  deps/venv/bin/python -I verify_bonus.py <局面数> [seed] [bias]  (bias: 後手の特典が成立しやすい局面を多く作る)
"""
import random
import signal
import subprocess
import sys
from pathlib import Path

import cshogi

ROOT = Path(__file__).resolve().parent
SENTE, GOTE = 0, 1
ORTH = [(-1, 0), (1, 0), (0, -1), (0, 1)]
DIAG = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
GOLD = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, 0)]
# 先手基準(行は上が -1)。(dr, dc, 走る?)
MOVES = {
    "P": [(-1, 0, 0)], "L": [(-1, 0, 1)], "N": [(-2, -1, 0), (-2, 1, 0)],
    "S": [(-1, -1, 0), (-1, 0, 0), (-1, 1, 0), (1, -1, 0), (1, 1, 0)],
    "G": [(a, b, 0) for a, b in GOLD],
    "K": [(a, b, 0) for a, b in ORTH + DIAG],
    "B": [(a, b, 1) for a, b in DIAG], "R": [(a, b, 1) for a, b in ORTH],
}
MOVES["+B"] = MOVES["B"] + [(a, b, 0) for a, b in ORTH]
MOVES["+R"] = MOVES["R"] + [(a, b, 0) for a, b in DIAG]
for k in ("+P", "+L", "+N", "+S"):
    MOVES[k] = MOVES["G"]
PROMOTABLE = {"P", "L", "N", "S", "B", "R"}
HAND_KINDS = ["P", "L", "N", "S", "G", "B", "R"]


def rel_row(color, r):  # 自分から見た段(0 = 敵陣の一番奥)
    return r if color == SENTE else 8 - r


def dead(color, kind, r):
    rr = rel_row(color, r)
    return (kind in ("P", "L") and rr == 0) or (kind == "N" and rr <= 1)


class Pos:
    def __init__(self, board, hands):
        self.b = board  # 長さ81のリスト: None か (color, kind)
        self.h = hands  # hands[color] = {kind: 数}

    def copy(self):
        return Pos(list(self.b), [dict(self.h[0]), dict(self.h[1])])

    def king(self, color):
        for i, p in enumerate(self.b):
            if p == (color, "K"):
                return i
        return None


def board_moves(pos, color, src):
    """src の駒の擬似合法手 (dst, 成るか)。自玉の安全は見ない。"""
    c, kind = pos.b[src]
    flip = 1 if color == SENTE else -1  # 後手は向きを反転
    r0, c0 = divmod(src, 9)
    for dr, dc, run in MOVES[kind]:
        dr, dc = dr * flip, dc * flip
        r, cc = r0 + dr, c0 + dc
        while 0 <= r < 9 and 0 <= cc < 9:
            dst = r * 9 + cc
            t = pos.b[dst]
            if t is not None and t[0] == color:
                break
            promo_zone = rel_row(color, r) <= 2 or rel_row(color, r0) <= 2
            if kind in PROMOTABLE and promo_zone:
                yield dst, True
            if not dead(color, kind, r):
                yield dst, False
            if t is not None or not run:
                break
            r += dr
            cc += dc


def apply_board(pos, color, src, dst, promo):
    q = pos.copy()
    c, kind = q.b[src]
    cap = q.b[dst]
    if cap is not None and cap[1] != "K":
        base = cap[1].lstrip("+")
        q.h[color][base] = q.h[color].get(base, 0) + 1
    q.b[src] = None
    q.b[dst] = (c, "+" + kind if promo else kind)
    return q


def apply_drop(pos, color, kind, dst):
    q = pos.copy()
    q.h[color][kind] -= 1
    q.b[dst] = (color, kind)
    return q


def attackers_reach(pos, color, target):
    """color のどれかの駒が target に動けるか(取れるか)。"""
    for i, p in enumerate(pos.b):
        if p is not None and p[0] == color:
            for dst, _ in board_moves(pos, color, i):
                if dst == target:
                    return True
    return False


def all_moves(pos, color):
    """(種類, src, dst, promo/kind) を順に返す。種類 = 'move' | 'drop'"""
    for i, p in enumerate(pos.b):
        if p is not None and p[0] == color:
            for dst, promo in board_moves(pos, color, i):
                yield ("move", i, dst, promo)
    for kind in HAND_KINDS:
        if pos.h[color].get(kind, 0) <= 0:
            continue
        for dst in range(81):
            if pos.b[dst] is not None:
                continue
            if dead(color, kind, dst // 9):
                continue
            if kind == "P" and any(pos.b[r * 9 + dst % 9] == (color, "P") for r in range(9)):
                continue  # 二歩
            yield ("drop", None, dst, kind)


def sente_has_safe_move(pos):
    """先手に、指したあと自玉が後手に取られない手があるか。"""
    for m in all_moves(pos, SENTE):
        q = apply_board(pos, SENTE, m[1], m[2], m[3]) if m[0] == "move" else apply_drop(pos, SENTE, m[3], m[2])
        sk = q.king(SENTE)
        if sk is None or not attackers_reach(q, GOTE, sk):
            return True
    return False


def gote_wins_after_capture(pos):
    """先手が後手玉を取った直後の局面(後手の番、後手に玉なし)。後手が勝てるか。"""
    sk = pos.king(SENTE)
    for m in all_moves(pos, GOTE):
        if m[0] == "move" and m[2] == sk:
            return True  # 後手の1手目で先手玉を取る
        q = apply_board(pos, GOTE, m[1], m[2], m[3]) if m[0] == "move" else apply_drop(pos, GOTE, m[3], m[2])
        if sente_has_safe_move(q):
            continue
        if m[0] == "drop" and m[3] == "P":
            # 打ち歩詰め: 歩自身が先手玉に王手をかけて、先手に逃れる手がない → 反則
            if attackers_reach_one(q, m[2], sk):
                continue
        return True
    return False


def attackers_reach_one(pos, src, target):
    return any(dst == target for dst, _ in board_moves(pos, GOTE, src))


def gote_bonus_wins(pos):
    gk = pos.king(GOTE)
    caps = []
    for i, p in enumerate(pos.b):
        if p is not None and p[0] == SENTE:
            for dst, promo in board_moves(pos, SENTE, i):
                if dst == gk:
                    caps.append((i, dst, promo))
    if not caps:
        return None  # 王手がかかっていない(局面が不正)
    for i, dst, promo in caps:
        q = apply_board(pos, SENTE, i, dst, promo)
        if not gote_wins_after_capture(q):
            return False  # 先手に、後手が勝てない取り方がある
    return True


# ---------- SFEN との変換 ----------
def to_sfen(pos):
    rows = []
    for r in range(9):
        s, empty = "", 0
        for c in range(9):
            p = pos.b[r * 9 + c]
            if p is None:
                empty += 1
                continue
            if empty:
                s += str(empty); empty = 0
            k = p[1]
            t = k if p[0] == SENTE else k.lower()
            s += t
        if empty:
            s += str(empty)
        rows.append(s)
    hand = ""
    for color in (SENTE, GOTE):
        for kind in ["R", "B", "G", "S", "N", "L", "P"]:
            n = pos.h[color].get(kind, 0)
            if n:
                hand += (str(n) if n > 1 else "") + (kind if color == SENTE else kind.lower())
    return "/".join(rows) + " w " + (hand or "-") + " 1"


def from_cshogi_sfen(sfen):
    parts = sfen.split()
    board = []
    for row in parts[0].split("/"):
        i = 0
        while i < len(row):
            ch = row[i]
            if ch.isdigit():
                board += [None] * int(ch); i += 1
                continue
            promo = ""
            if ch == "+":
                promo = "+"; i += 1; ch = row[i]
            board.append((SENTE if ch.isupper() else GOTE, promo + ch.upper())); i += 1
    hands = [{}, {}]
    if parts[2] != "-":
        n = 1
        for ch in parts[2]:
            if ch.isdigit():
                n = int(ch)
            else:
                hands[SENTE if ch.isupper() else GOTE][ch.upper()] = n
                n = 1
    return Pos(board, hands)


# ---------- ランダムな「後手が詰まされた局面」 ----------
def random_pos(rng, bias=False):
    b = [None] * 81
    h = [{}, {}]
    gc = rng.choice([0, 0, 1, 2, 3, 4, 5, 6, 7, 8])
    gr = rng.choice([0, 0, 0, 1, 1, 2])
    gk = gr * 9 + gc
    b[gk] = (GOTE, "K")
    free = [i for i in range(81) if b[i] is None]
    sk = rng.choice([i for i in free if i // 9 >= (6 if bias else 4)])
    b[sk] = (SENTE, "K")
    pawn_cols = [set(), set()]

    def place(color, kind, sq):
        r, c = divmod(sq, 9)
        if b[sq] is not None or dead(color, kind, r):
            return
        if kind == "P":
            if c in pawn_cols[color]:
                return
            pawn_cols[color].add(c)
        b[sq] = (color, kind)

    def near(center, spread):
        r0, c0 = divmod(center, 9)
        r = min(8, max(0, r0 + rng.randint(-spread, spread)))
        c = min(8, max(0, c0 + rng.randint(-spread, spread)))
        return r * 9 + c

    kinds = ["P", "L", "N", "S", "G", "B", "R", "+P", "+S", "+B", "+R", "+N", "+L"]
    for _ in range(rng.randint(2, 9)):  # 先手: 後手玉の近く
        place(SENTE, rng.choice(kinds), near(gk, 3))
    for _ in range(rng.randint(0, 4)):  # 先手: 自玉の近く
        place(SENTE, rng.choice(kinds), near(sk, 2))
    for _ in range(rng.randint(0, 6)):  # 後手: 後手玉の近く
        place(GOTE, rng.choice(kinds), near(gk, 2))
    for _ in range(rng.randint(3, 8) if bias else rng.randint(0, 4)):  # 後手: 先手玉の近く(特典用)
        place(GOTE, rng.choice(kinds), near(sk, 3))
    for color in (SENTE, GOTE):
        for kind in HAND_KINDS:
            if rng.random() < ((0.6 if bias else 0.25) if color == GOTE else 0.1):
                h[color][kind] = rng.randint(1, 2 if kind != "P" else 3)
    return Pos(b, h)


LIMIT = {"P": 18, "L": 4, "N": 4, "S": 4, "G": 4, "B": 2, "R": 2}


def piece_counts_ok(pos):
    n = {}
    for p in pos.b:
        if p is not None and p[1] != "K":
            k = p[1].lstrip("+")
            n[k] = n.get(k, 0) + 1
    for color in (SENTE, GOTE):
        for k, v in pos.h[color].items():
            n[k] = n.get(k, 0) + v
    return all(v <= LIMIT[k] for k, v in n.items())


def is_gote_mated(pos):
    if not piece_counts_ok(pos):
        return None
    """cshogi で、後手番・王手・合法手なし かつ 先手玉が王手されていない(局面が合法)かを確かめる。"""
    sfen = to_sfen(pos)
    bd = cshogi.Board()
    try:
        bd.set_sfen(sfen)
    except Exception:
        return None
    if not bd.is_ok():
        return None
    if not bd.is_check() or list(bd.legal_moves):
        return None
    flip = cshogi.Board()
    flip.set_sfen(sfen.replace(" w ", " b ", 1))
    if flip.is_check():  # 先手玉に王手がかかったまま後手番 = 不正
        return None
    return sfen


class Engine:
    def __init__(self):
        import os
        self.p = subprocess.Popen([str(ROOT / "work/yo_v900_aoba_2h")], cwd=ROOT / "work", text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  env=dict(os.environ, BONUS_RULE="case2"))
        for line in ["usi", f"setoption name EvalDir value {ROOT / 'work/models/m000'}", "setoption name Threads value 1",
                     "setoption name BookFile value no_book", "isready"]:
            self.send(line)
        self.until("readyok")

    def send(self, s):
        self.p.stdin.write(s + "\n"); self.p.stdin.flush()

    def until(self, key):
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("engine exited")
            if line.split()[:1] == [key]:
                return line.split()

    def verdict(self, sfen):
        self.send("position sfen " + sfen)
        self.send("go nodes 1")
        return self.until("bestmove")[1]


def main():
    n = int(sys.argv[1]); seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    bias = len(sys.argv) > 3 and sys.argv[3] == "bias"
    rng = random.Random(seed)
    eng = Engine()
    tried = got = skipped = 0
    signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError()))
    stats = {"ref_win": 0, "ref_lose": 0, "agree": 0}
    bad = []
    while got < n:
        tried += 1
        sfen = is_gote_mated(random_pos(rng, bias))
        if sfen is None:
            continue
        got += 1
        pos = from_cshogi_sfen(sfen)
        signal.alarm(20)  # 審判の全探索が重い局面は飛ばす(数えて報告する)
        try:
            ref = gote_bonus_wins(pos)
        except TimeoutError:
            skipped += 1
            got -= 1
            continue
        finally:
            signal.alarm(0)
        eng_v = eng.verdict(sfen)
        stats["ref_win" if ref else "ref_lose"] += 1
        ok = (eng_v == "win") == bool(ref) and eng_v in ("win", "resign")
        stats["agree"] += ok
        if not ok:
            bad.append((sfen, ref, eng_v))
        if got % 200 == 0:
            print(got, "tried", tried, "skipped", skipped, stats, flush=True)
    print("局面数", got, "(試した配置", tried, "、審判が時間切れで飛ばした", skipped, ")", stats)
    for s in bad[:20]:
        print("不一致", s)


if __name__ == "__main__":
    main()
