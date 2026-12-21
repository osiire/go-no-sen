"""後の先ルール(後手が詰まされたあと、後手が玉以外の駒で王手放置の1手を指し、先手を詰ませれば後手の勝ち)の審判のテスト。

    python3 -m unittest discover -s tests -v        (shogi_balance/ で実行。数秒。cshogi と g++ が要る)

bonus.h(後の先の審判)を g++ でビルドして、次を調べる。
  1. 手で作った局面(勝てる・守られていて勝てない・打ち歩詰め)
  2. 固定データ fixtures.jsonl(make_fixtures.py が通常ルールの教師データから作ったもの)の期待値
  3. 別実装(reference_go_no_sen.py)との一致
  4. 局面を変えても結論が変わらない性質(左右反転、持ち駒の追加)
  5. (環境変数 GO_NO_SEN_ENGINE と GO_NO_SEN_EVAL を指定したときだけ)エンジンの根の判定 win / resign
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cshogi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import reference_go_no_sen as R

FIXTURES = [json.loads(l) for l in (HERE / "fixtures.jsonl").read_text().splitlines()]

# 手で作った局面。(名前, sfen, 後手が勝てるか, 理由)
HAND = [
    ("金打ち", "l7k/8G/8P/9/9/9/9/2G6/1KG6 w g 1", True,
     "後手が9八へ金を打つと、先手玉(8九)は9九・8八・9八のどこへも行けず、金は9一の香が守っていて取れない"),
    ("金を取れる", "8k/8G/8P/9/9/9/9/2G6/1KG6 w g 1", False,
     "上と同じだが、9一の香がない。9八の金を先手玉が取れるので、後手は詰ませられない"),
    ("打ち歩詰め", "8k/8G/8P/9/9/9/1g7/1S7/KL7 w p 1", False,
     "後手が9八に歩を打つと先手玉(9九)は詰むが、打ち歩詰めは反則。ほかに先手を詰ませる手はない"),
]


def mirror(sfen):
    """左右反転した SFEN(盤の各段を逆順にする)。"""
    pos, turn, hands, n = sfen.split()
    rows = []
    for row in pos.split("/"):
        toks, i = [], 0
        while i < len(row):
            toks.append(row[i:i + 2] if row[i] == "+" else row[i])
            i += 2 if row[i] == "+" else 1
        rows.append("".join(reversed(toks)))
    return " ".join(["/".join(rows), turn, hands, n])


def add_hand(sfen, piece):
    """持ち駒を1枚足す(piece: 大文字=先手、小文字=後手)。"""
    pos, turn, hands, n = sfen.split()
    d, num = {}, ""
    for ch in ("" if hands == "-" else hands):
        if ch.isdigit():
            num += ch
        else:
            d[ch] = int(num or 1)
            num = ""
    d[piece] = d.get(piece, 0) + 1
    order = "RBGSNLPrbgsnlp"
    s = "".join((str(d[c]) if d[c] > 1 else "") + c for c in order if c in d)
    return " ".join([pos, turn, s, n])


class JudgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls.tmp.name)
        (tmp / "bonus.h").write_text((ROOT / "bonus.h").read_text())
        cls.exe = tmp / "judge"
        subprocess.run(["g++", "-O2", "-std=c++17", "-I", str(tmp), "-o", str(cls.exe), str(HERE / "go_no_sen_judge.cpp")], check=True)
        # 右辺は、固定データと手で作った局面と、性質のテストに使う局面を最初に1回で判定しておく
        cls.cache = {}
        cls.judge(sorted({f["sfen"] for f in FIXTURES} | {h[1] for h in HAND}))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def judge(cls, sfens):
        todo = [s for s in dict.fromkeys(sfens) if s not in cls.cache]
        if todo:
            r = subprocess.run([str(cls.exe)], input="\n".join(todo) + "\n", capture_output=True, text=True, check=True,
                               env=dict(os.environ, BONUS_RULE="go-no-sen"))
            out = [bool(int(x)) for x in r.stdout.split()]
            assert len(out) == len(todo)
            cls.cache.update(zip(todo, out))
        return [cls.cache[s] for s in sfens]

    # ---- 1. 手で作った局面 ----
    def test_hand_made_positions_are_mated_gote(self):
        for name, s, _, _ in HAND:
            with self.subTest(name):
                b = cshogi.Board(s)
                self.assertTrue(b.is_check() and not any(True for _ in b.legal_moves), "後手が詰まされた局面ではない")

    def test_hand_made_positions(self):
        for (name, s, want, why), got in zip(HAND, self.judge([h[1] for h in HAND])):
            with self.subTest(name):
                self.assertEqual(got, want, why)

    # ---- 2. 固定データ ----
    def test_fixtures_are_mated_gote(self):
        bad = []
        for f in FIXTURES:
            b = cshogi.Board(f["sfen"])
            if not (b.turn == cshogi.WHITE and b.is_check() and not any(True for _ in b.legal_moves)):
                bad.append(f["sfen"])
        self.assertEqual(bad, [])

    def test_fixture_expectations(self):
        got = self.judge([f["sfen"] for f in FIXTURES])
        for kind in ("win", "lose", "pawn_drop_only", "king_move_only"):
            bad = [f["sfen"] for f, g in zip(FIXTURES, got) if f["kind"] == kind and g != f["gote_wins"]]
            with self.subTest(kind):
                self.assertTrue(any(f["kind"] == kind for f in FIXTURES))
                self.assertEqual(bad, [])

    # ---- 3. 別実装との一致 ----
    def test_matches_reference_implementation(self):
        sfens = [f["sfen"] for f in FIXTURES] + [h[1] for h in HAND]
        bad = [s for s, g in zip(sfens, self.judge(sfens)) if g != R.judge(s)]
        self.assertEqual(bad, [])

    def test_reference_distinguishes_the_variants(self):
        """別実装の2つの版(打ち歩詰めを許す・玉を動かせる)が、それぞれ固定データの該当局面だけで結論を変える。"""
        for f in FIXTURES:
            if f["kind"] == "pawn_drop_only":
                self.assertTrue(R.judge(f["sfen"], pawn_drop_mate_illegal=False))
                self.assertFalse(R.judge(f["sfen"], allow_king=True))
            elif f["kind"] == "king_move_only":
                self.assertTrue(R.judge(f["sfen"], allow_king=True))
                self.assertFalse(R.judge(f["sfen"], pawn_drop_mate_illegal=False))

    # ---- 4. 局面を変えても結論が変わらない性質 ----
    def test_mirror_symmetry(self):
        sfens = [f["sfen"] for f in FIXTURES] + [h[1] for h in HAND]
        self.assertEqual(self.judge(sfens), self.judge([mirror(s) for s in sfens]))

    def test_more_gote_pieces_never_hurt_gote(self):
        """後手の持ち駒(歩以外)を増やすと、後手の手が増えるだけ。勝てた局面は勝てたまま。"""
        wins = [f["sfen"] for f in FIXTURES if f["gote_wins"]] + [h[1] for h in HAND if h[2]]
        for piece in "lnsgbr":
            with self.subTest(piece):
                self.assertTrue(all(self.judge([add_hand(s, piece) for s in wins])))

    def test_more_sente_pieces_never_hurt_sente(self):
        """先手の持ち駒を増やすと、先手の逃げ方が増えるだけ。勝てなかった局面は勝てないまま。"""
        loses = [f["sfen"] for f in FIXTURES if not f["gote_wins"]] + [h[1] for h in HAND if not h[2]]
        for piece in "LNSGBR":
            with self.subTest(piece):
                self.assertFalse(any(self.judge([add_hand(s, piece) for s in loses])))

    # ---- 5. エンジンの根の判定(任意) ----
    @unittest.skipUnless(os.environ.get("GO_NO_SEN_ENGINE") and os.environ.get("GO_NO_SEN_EVAL"),
                         "GO_NO_SEN_ENGINE(後の先のパッチを当てたエンジン)と GO_NO_SEN_EVAL(評価関数のフォルダ)を指定する")
    def test_engine_root_verdict(self):
        env = dict(os.environ, BONUS_RULE=os.environ.get("GO_NO_SEN_RULE", "go-no-sen"))
        p = subprocess.Popen([os.environ["GO_NO_SEN_ENGINE"]], env=env, text=True, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1)

        def send(s):
            p.stdin.write(s + "\n")

        def until(k):
            while True:
                l = p.stdout.readline()
                self.assertTrue(l, "エンジンが終了した")
                if l.startswith(k):
                    return l.split()

        for c in ("usi", f"setoption name EvalDir value {os.environ['GO_NO_SEN_EVAL']}",
                  f"setoption name FV_SCALE value {os.environ.get('GO_NO_SEN_FV_SCALE', '24')}",
                  "setoption name Threads value 1", "setoption name USI_Hash value 16", "isready"):
            send(c)
        until("readyok")
        sample = [f for f in FIXTURES if f["kind"] in ("win", "lose", "pawn_drop_only", "king_move_only")][::3]
        try:
            for f in sample:
                send("usinewgame")
                send("isready")
                until("readyok")
                send("position sfen " + f["sfen"])
                send("go nodes 1000")
                got = until("bestmove")[1]
                self.assertEqual(got, "win" if f["gote_wins"] else "resign", f["sfen"])
        finally:
            send("quit")
            p.wait()


if __name__ == "__main__":
    unittest.main()
