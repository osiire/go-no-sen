"""案2(後手の特典)つきの自己対局で、学習データを作る。1つのプロセスが1つのコアを使う。

    python learn/selfplay.py <出力フォルダ名> <ID> <CPU> [止める時刻(unix秒)]

環境変数: EVAL_DIR(評価関数のフォルダ、省略時は元のAobaNNUE)、GEN_NODES(1手の局面数、既定2万)、
          GEN_RANDOM(序盤にランダムな手を指す確率、既定0.10)
出力 work/<出力フォルダ名>/w<ID>.txt の各行は "<sfen>|<探索の点数>|<結果>"。
点数は手番側から見た探索の点(案2のルールで読んだもの)。結果は手番側から見て 2=勝ち 1=引き分け 0=負け、
序盤にランダムな手を指した局面は -1。sfen には実際の手番(b/w)が入る。
対局は、詰み・千日手・入玉・300手のどれかまで最後まで指す(点数による打ち切りは既定で無し)。
終わり方は w<ID>.end に「理由|手数|記録した局面数」で1局1行追記する(学習には使わない統計)。
開始局面は、前回の学習データ(deps/dataset)の均衡した定跡局面から選ぶ。
"""
import faulthandler
import os
import random
import subprocess
import sys
import time
from pathlib import Path

import cshogi
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GEAR = ROOT / "deps"
sys.path[:0] = [str(ROOT), str(HERE)]
import match  # noqa: E402  repetition()
from rows import row_to_sfen  # noqa: E402

WORK = ROOT / "work"
EVAL_DIR = os.environ.get("EVAL_DIR", str(WORK / "aoba_x/AobaNNUE/eval"))
NODES = int(os.environ.get("GEN_NODES", "20000"))
RANDOM_MOVE = float(os.environ.get("GEN_RANDOM", "0.10"))
RANDOM_PLIES = 24
MAX_PLY = 300
# 点数による打ち切り(既定は無し=詰み・千日手・入玉・300手まで最後まで指す)。
# 2026-12-03 までの day001 は 3000点が6手続いたら打ち切る設定で作った。使うなら GEN_ADJUDICATE_PLIES=6
ADJUDICATE = 3000
ADJUDICATE_PLIES = int(os.environ.get("GEN_ADJUDICATE_PLIES", "0"))


class Engine:
    def __init__(self, cpu):
        self.p = subprocess.Popen(["taskset", "-c", str(cpu), "nice", str(WORK / os.environ.get("ENGINE_EXE", "yo_v900_aoba_bonus"))], cwd=WORK,
                                  env=dict(os.environ, BONUS_RULE="case2"), text=True, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.send("usi")
        self.until("usiok")
        for o in (f"EvalDir value {EVAL_DIR}", "FV_SCALE value 40", "BookFile value no_book", "Threads value 1",
                  "USI_Hash value 64", "MaxMovesToDraw value 0", "PvInterval value 100000"):
            self.send("setoption name " + o)
        self.send("isready")
        self.until("readyok")

    def send(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()

    def until(self, key):
        score = None
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("engine exited")
            w = line.split()
            if "score" in w:
                i = w.index("score")
                v = w[i + 2]
                score = int(v) if w[i + 1] == "cp" else (-32000 if v.startswith("-") else 32000)
            if w and w[0] == key:
                return w, score

    def ask(self, start, moves):
        self.send(f"position sfen {start}" + (" moves " + " ".join(moves) if moves else ""))
        self.send(f"go nodes {NODES}")
        return self.until("bestmove")


def play(engine, start, rng):
    board = cshogi.Board(start)
    moves, records = [], []
    history = [(start.rsplit(" ", 1)[0], board.is_check())]
    last_random, lopsided, leader = -1, 0, 0
    engine.send("usinewgame")
    winner = None  # 0 = 先に指した側, 1 = もう一方, None = 引き分け
    reason = "maxply"
    while len(moves) < MAX_PLY:
        side = len(moves) % 2  # 0 = 開始局面の手番側。開始局面は必ず先手番なので、0 = 先手
        no_moves = not list(board.legal_moves)
        if no_moves and side == 0:
            winner, reason = 1, "sente_mated"
            break
        words, score = engine.ask(start, moves)
        best = words[1]
        if no_moves:  # 後手が詰まされた。エンジンが「win」なら、後手の特典が成立
            winner = 1 if best == "win" else 0
            reason = "gote_mated_bonus_wins" if best == "win" else "gote_mated_sente_wins"
            break
        if best == "resign":
            winner, reason = 1 - side, "resign"
            break
        if best == "win":
            winner = side if board.is_nyugyoku() else 1 - side
            reason = "nyugyoku" if board.is_nyugyoku() else "win_but_not_nyugyoku"
            break
        if score is not None and abs(score) < 30000 and not board.is_check():
            records.append((board.sfen(), score, side, len(moves)))
        if ADJUDICATE_PLIES and score is not None and abs(score) >= ADJUDICATE:
            now = side if score > 0 else 1 - side
            lopsided = lopsided + 1 if now == leader else 1
            leader = now
            if lopsided >= ADJUDICATE_PLIES:
                winner, reason = leader, "adjudicated"
                break
        else:
            lopsided = 0
        if len(moves) < RANDOM_PLIES and rng.random() < RANDOM_MOVE:
            move = rng.choice(list(board.legal_moves))
            best = cshogi.move_to_usi(move)
            last_random = len(moves)
        else:
            move = board.move_from_usi(best)
        if not board.is_legal(move):
            raise RuntimeError(f"illegal move {best} in {board.sfen()}")
        board.push(move)
        moves.append(best)
        history.append((board.sfen().rsplit(" ", 1)[0], board.is_check()))
        r = match.repetition(history)
        if r is not None:
            winner = None if r == "draw" else 1 - r
            reason = "repetition_" + str(r)
            break
    lines = []
    for sfen, score, side, ply in records:
        result = -1 if ply <= last_random else 1 if winner is None else 2 if winner == side else 0
        lines.append(f"{sfen}|{score}|{result}\n")
    return lines, f"{reason}|{len(moves)}|{len(records)}\n"


def main():
    name, worker, cpu = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    stop_at = float(sys.argv[4]) if len(sys.argv) > 4 else float("inf")
    out = WORK / name
    out.mkdir(parents=True, exist_ok=True)
    data = GEAR / "dataset"
    board = np.memmap(data / "board.u8", np.uint8, "r").reshape(-1, 95)
    score = np.memmap(data / "score.i32", np.int32, "r")
    split = np.memmap(data / "split.u8", np.uint8, "r")
    rng = random.Random(int.from_bytes(os.urandom(8), "little"))
    engine = Engine(cpu)
    with open(out / f"w{worker:02d}.txt", "a") as f, open(out / f"w{worker:02d}.end", "a") as fe:
        extra_stop = os.environ.get("EXTRA_STOP_FILE")  # 昼だけ追加するワーカー用の、止める印(extra_gen.sh)
        while time.time() < stop_at and not (out / "STOP").exists() and not (extra_stop and os.path.exists(extra_stop)):
            i = rng.randrange(len(split))
            if split[i] != 0 or abs(int(score[i])) >= 200:
                continue
            faulthandler.dump_traceback_later(600, exit=True)
            lines, end = play(engine, row_to_sfen(np.array(board[i])), rng)
            f.write("".join(lines))
            f.flush()
            fe.write(end)  # 終わり方|指した手数|記録した局面数(w<ID>.endは学習に使わない統計)
            fe.flush()
    engine.send("quit")


if __name__ == "__main__":
    main()
