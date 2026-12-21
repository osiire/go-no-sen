"""同じエンジン・同じ評価関数どうしの自己対局で、先手と後手の勝敗を測る(後の先ルール用)。

    python3 selfplay.py play --engine <エンジン> --eval <評価関数のフォルダ> --fv <FV_SCALE> \\
        --rule <normal|go-no-sen> --games 1000 --nodes 200000 --out results/xxx.jsonl [--cpus "0 1 2 3"]
    python3 selfplay.py summary results/xxx.jsonl ...

- エンジンは patches/ のビルドスクリプトで作ったもの(環境変数 BONUS_RULE でルールを選ぶ)。
- 開始局面は openings.txt の1行ごとに1局(同じ序盤を、ルールを変えても使う)。
- 結果は1局1行の JSON(--out)。途中で止めても、同じコマンドで続きから再開できる。
  game=開始局面の番号、winner=0 先手 / 1 後手 / null 引き分け、reason、plies=手数、
  moves=開始局面から終局までのUSIの手(空白区切り)、
  scores=エンジンが考えるたびの最後の評価値(指す側から見た値。詰みは m<手数>、取れなければ ?。
  開始局面の手には無い。投了・勝ち宣言をした局は、その判断の評価値が1つ多い)。
- 必要なもの: Python 3、cshogi(`pip install cshogi`)、Linux(`taskset` を使う。--cpus を省くと固定しない)。
"""
import argparse
import asyncio
import json
import os
import shutil
from pathlib import Path

import cshogi

HERE = Path(__file__).resolve().parent
MAX_PLY = 320


class Engine:
    score = None

    async def start(self, exe, evaldir, fv, rule, cpu):
        cmd = [str(exe)]
        if cpu is not None:
            cmd = ["taskset", "-c", str(cpu), "nice"] + cmd
        self.p = await asyncio.create_subprocess_exec(
            *cmd, env=dict(os.environ, BONUS_RULE=rule), stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, limit=1 << 20)
        self.send("usi")
        await self.until("usiok")
        for o in ("BookFile value no_book", "Threads value 1", "USI_Hash value 128",
                  f"MaxMovesToDraw value {MAX_PLY}", f"EvalDir value {evaldir}", f"FV_SCALE value {fv}"):
            self.send("setoption name " + o)
        self.send("isready")
        await self.until("readyok", 120)

    def send(self, line):
        self.p.stdin.write((line + "\n").encode())

    async def until(self, key, timeout=300):
        while True:
            line = await asyncio.wait_for(self.p.stdout.readline(), timeout)
            if not line:
                raise RuntimeError("engine exited")
            text = line.decode(errors="replace").strip()
            if text.startswith("info") and " score " in text:
                w = text.split()
                k = w.index("score")
                self.score = ("m" if w[k + 1] == "mate" else "") + w[k + 2]
            if text.startswith(key):
                return text

    async def stop(self):
        if self.p.returncode is None:
            self.p.kill()
            await self.p.wait()


def repetition(history):
    """4回目の同一局面。None / "draw" / 負ける側(0=先手, 1=後手。連続王手の千日手)"""
    where = [i for i, (k, _) in enumerate(history) if k == history[-1][0]]
    if len(where) < 4:
        return None
    for parity in (0, 1):
        idx = [i for i in range(where[0] + 1, len(history)) if (i - 1) % 2 == parity]
        if idx and all(history[i][1] for i in idx):
            return parity
    return "draw"


async def play(a, opening, cpu):
    """戻り値: (勝者 0=先手 / 1=後手 / None, 理由, 手数, 手, 評価値)"""
    engines = [Engine(), Engine()]
    moves, scores = opening.split(), []
    try:
        for e in engines:
            await e.start(a.engine, a.eval, a.fv, a.rule, cpu)
            e.send("usinewgame")
        board = cshogi.Board()
        key = lambda: board.sfen().rsplit(" ", 1)[0]
        history = [(key(), False)]
        for m in moves:
            board.push_usi(m)
            history.append((key(), board.is_check()))
        while len(moves) < MAX_PLY:
            side = board.turn
            e = engines[side]
            e.send("position startpos moves " + " ".join(moves))
            e.score = None
            e.send(f"go nodes {a.nodes}")
            best = (await e.until("bestmove")).split()[1]
            scores.append(e.score or "?")
            if best == "resign":
                return 1 - side, "resign", len(moves), moves, scores
            if best == "win":
                if board.is_nyugyoku():
                    return side, "declaration", len(moves), moves, scores
                if side == 1 and board.is_check() and not list(board.legal_moves):
                    return 1, "bonus", len(moves), moves, scores  # 詰まされた後手が、特典で勝つ
                return 1 - side, "false win", len(moves), moves, scores
            move = board.move_from_usi(best)
            if not board.is_legal(move):
                raise RuntimeError(f"illegal move {best}: " + " ".join(moves))
            board.push(move)
            moves.append(best)
            history.append((key(), board.is_check()))
            r = repetition(history)
            if r == "draw":
                return None, "repetition", len(moves), moves, scores
            if r is not None:
                return 1 - r, "perpetual", len(moves), moves, scores
        return None, "max moves", len(moves), moves, scores
    finally:
        for e in engines:
            await e.stop()


async def run(a):
    openings = (HERE / "openings.txt").read_text().splitlines()
    assert a.games <= len(openings)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["game"] for x in out.read_text().splitlines()} if out.exists() else set()
    queue = [g for g in range(a.games) if g not in done]
    cpus = [int(c) for c in a.cpus.split()] if a.cpus else [None] * (os.cpu_count() or 1)
    if cpus[0] is not None and not shutil.which("taskset"):
        raise SystemExit("taskset がありません。--cpus を省いてください")

    async def worker(cpu):
        while queue:
            g = queue.pop(0)
            try:
                w, why, plies, moves, scores = await play(a, openings[g], cpu)
            except Exception as e:
                print(f"FAILURE game {g}: {type(e).__name__}: {e}", flush=True)
                continue
            with open(out, "a") as f:
                f.write(json.dumps({"game": g, "winner": w, "reason": why, "plies": plies,
                                    "moves": " ".join(moves), "scores": " ".join(scores)}) + "\n")

    await asyncio.gather(*(worker(c) for c in cpus))


def summary(paths):
    for path in paths:
        rows = [json.loads(x) for x in open(path)]
        s = sum(r["winner"] == 0 for r in rows)
        g = sum(r["winner"] == 1 for r in rows)
        if s + g == 0:
            continue
        share = s / (s + g)
        err = 1.96 * (share * (1 - share) / (s + g)) ** 0.5
        print(f"{path}: {len(rows)}局 先手勝ち {s} 後手勝ち {g} 引き分け {len(rows)-s-g} 先手の割合 {share:.1%} ±{err:.1%}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("play")
    q.add_argument("--engine", required=True)
    q.add_argument("--eval", required=True)
    q.add_argument("--fv", type=int, required=True)
    q.add_argument("--rule", choices=["normal", "go-no-sen"], required=True)
    q.add_argument("--games", type=int, default=1000)
    q.add_argument("--nodes", type=int, default=200000)
    q.add_argument("--out", required=True)
    q.add_argument("--cpus", default="")
    s = sub.add_parser("summary")
    s.add_argument("files", nargs="+")
    a = p.parse_args()
    if a.cmd == "summary":
        summary(a.files)
    else:
        asyncio.run(run(a))
