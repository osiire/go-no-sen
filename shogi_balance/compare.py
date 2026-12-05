"""水匠5(256x2)とAobaNNUE(768x2)を、同じソース(やねうら王V9.00)で対局させる。通常ルール。

    python compare.py nodes <局数> <1手の局面数>     同じ読みの量
    python compare.py time  <局数> <1手のミリ秒>     同じ時間
    python compare.py self  <局数> <1手の局面数>     AobaNNUEどうしで先手・後手の勝率(通常ルール)
    python compare.py selfc2 <局数> <1手の局面数>   同じく案2(後手の特典)つき
    python compare.py selfnew <局数> <局面数>   学び直した新モデルどうし(案2)。NEW_EVAL=モデルのフォルダ BONUS_RULE_NEW2H=case2 CMP_OUT=results/self_selfnew_<名前>_<局面数>.jsonl
    python compare.py newold <局数> <局面数>    新モデル(案2) 対 元のAobaNNUE(案2)。BONUS_RULE_AOBABONUS=case2 も必要。勝ちの数は新モデル側
    python compare.py summary
結果は results/cmp_*.jsonl。先後を入れ替えた2局が1組。
"""
import asyncio
import glob
import json
import math
import os
import sys
from pathlib import Path

import cshogi

import match  # repetition() だけ使う

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
CPUS = [int(c) for c in os.environ.get("CPUS", "0 2 4 6 8 10 12 14").split()]
ENGINES = {
    "suisho": (WORK / "yo_v900_suisho", HERE / "deps/suisho5", 24),
    "aoba": (WORK / "yo_v900_aoba", WORK / "aoba_x/AobaNNUE/eval", 40),
    "aobabonus": (WORK / "yo_v900_aoba_bonus", WORK / "aoba_x/AobaNNUE/eval", 40),
    # 学び直した新モデル(出口2つ)。評価関数のフォルダは環境変数 NEW_EVAL。ルールは BONUS_RULE_NEW2H=case2
    "new2h": (WORK / "yo_v900_aoba_2h", Path(os.environ.get("NEW_EVAL", WORK / "models/try")), 40),
    # 前の日のモデル(出口2つ)。評価関数のフォルダは環境変数 PREV_EVAL、ルールは BONUS_RULE_PREV2H=case2
    "prev2h": (WORK / "yo_v900_aoba_2h", Path(os.environ.get("PREV_EVAL", WORK / "models/dup")), 40),
}
MAX_PLY = 320


class Engine:
    async def start(self, name, cpu):
        exe, evaldir, fv = ENGINES[name]
        self.p = await asyncio.create_subprocess_exec(
            "taskset", "-c", str(cpu), "nice", str(exe), cwd=WORK,
            env=dict(os.environ, BONUS_RULE=os.environ.get("BONUS_RULE_" + name.upper(), "normal")),
            stdin=asyncio.subprocess.PIPE,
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

    async def until(self, key, timeout=120):
        while True:
            line = await asyncio.wait_for(self.p.stdout.readline(), timeout)
            if not line:
                raise RuntimeError("engine exited")
            text = line.decode(errors="replace").strip()
            if text.startswith(key):
                return text

    async def stop(self):
        if self.p.returncode is None:
            self.p.kill()
            await self.p.wait()


async def play(opening, names, cpu, go):
    """names[0] が先手。戻り値 (勝った側 0/1/None, 理由, 手数)"""
    engines = [Engine(), Engine()]
    try:
        for e, n in zip(engines, names):
            await e.start(n, cpu)
            e.send("usinewgame")
        board = cshogi.Board()
        moves = opening.split()
        history = [(board.sfen().rsplit(" ", 1)[0], False)]
        for m in moves:
            board.push_usi(m)
            history.append((board.sfen().rsplit(" ", 1)[0], board.is_check()))
        while len(moves) < MAX_PLY:
            side = board.turn
            e = engines[side]
            e.send("position startpos moves " + " ".join(moves))
            e.send("go " + go)
            best = (await e.until("bestmove")).split()[1]
            if best == "resign":
                return 1 - side, "resign", len(moves)
            if best == "win":
                if board.is_nyugyoku():
                    return side, "declaration", len(moves)
                if side == 1 and board.is_check() and not list(board.legal_moves):
                    return 1, "bonus", len(moves)  # 案2: 詰んだ後手の特典
                return 1 - side, "false win", len(moves)
            move = board.move_from_usi(best)
            if not board.is_legal(move):
                raise RuntimeError(f"illegal move {best}: " + " ".join(moves))
            board.push(move)
            moves.append(best)
            history.append((board.sfen().rsplit(" ", 1)[0], board.is_check()))
            r = match.repetition(history)
            if r == "draw":
                return None, "repetition", len(moves)
            if r is not None:
                return 1 - r, "perpetual", len(moves)
        return None, "max moves", len(moves)
    finally:
        for e in engines:
            await e.stop()


async def run(kind, games, amount):
    go = f"nodes {amount}" if kind in ("nodes", "self", "selfc2", "selfnew", "newold", "newprev") else f"movetime {amount}"
    openings = (HERE / "openings.txt").read_text().splitlines()[int(os.environ.get("OPEN_OFFSET", "0")):]  # 序盤の使い始めの位置(既定0)
    if kind in ("self", "selfc2", "selfnew"):  # 同じ側どうしなので、1つの序盤を1局だけ指す
        openings = [o for o in openings for _ in (0, 1)]
    assert games <= 2 * len(openings)
    out = HERE / os.environ.get("CMP_OUT", f"results/{'self' if kind.startswith('self') else 'cmp'}_{kind}_{amount}.jsonl")
    done = {json.loads(x)["game"] for x in out.read_text().splitlines()} if out.exists() else set()
    queue = [g for g in range(games) if g not in done]

    async def worker(cpu):
        while queue:
            g = queue.pop(0)
            names = ("new2h",) * 2 if kind == "selfnew" else (("new2h", "aobabonus") if g % 2 == 0 else ("aobabonus", "new2h")) if kind == "newold" else (("new2h", "prev2h") if g % 2 == 0 else ("prev2h", "new2h")) if kind == "newprev" else ("aobabonus",) * 2 if kind == "selfc2" else ("aoba", "aoba") if kind == "self" else ("suisho", "aoba") if g % 2 == 0 else ("aoba", "suisho")
            try:
                w, why, plies = await play(openings[g // 2], names, cpu, go)
            except Exception as e:
                print(f"FAILURE game {g}: {type(e).__name__}: {e}", flush=True)
                continue
            me = "new2h" if kind in ("newold", "newprev") else "aoba"
            score_aoba = 0.5 if w is None else float(names[w] == me)
            with open(out, "a") as f:
                f.write(json.dumps({"game": g, "aoba": score_aoba, "winner": w, "reason": why, "plies": plies}) + "\n")

    await asyncio.gather(*(worker(c) for c in CPUS))


def elo(x):
    x = min(max(x, 1e-3), 1 - 1e-3)
    return -400 * math.log10(1 / x - 1)


def summary():
    for path in sorted(glob.glob(str(HERE / "results/self_*.jsonl"))):
        rows = [json.loads(x) for x in open(path)]
        n = len(rows)
        s = sum(r["winner"] == 0 for r in rows)
        g = sum(r["winner"] == 1 for r in rows)
        share = s / (s + g)
        err = 1.96 * (share * (1 - share) / (s + g)) ** 0.5
        print(f"{Path(path).stem}: games {n}, sente {s/n:.1%} gote {g/n:.1%} draw {(n-s-g)/n:.1%}, "
              f"sente share {share:.1%} ±{err:.1%}")
    for path in sorted(glob.glob(str(HERE / "results/cmp_*.jsonl"))):
        rows = [json.loads(x) for x in open(path)]
        pairs = {}
        for r in rows:
            pairs.setdefault(r["game"] // 2, []).append(r["aoba"])
        means = [sum(v) / 2 for v in pairs.values() if len(v) == 2]
        n = len(rows)
        s = sum(r["aoba"] for r in rows) / n
        w = sum(r["aoba"] == 1 for r in rows)
        l = sum(r["aoba"] == 0 for r in rows)
        line = f"{Path(path).stem}: games {n}, AobaNNUE wins {w} losses {l} draws {n - w - l}, score {s:.1%}"
        if len(means) > 1:
            m = sum(means) / len(means)
            se = math.sqrt(sum((x - m) ** 2 for x in means) / (len(means) - 1) / len(means))
            line += f", Elo {elo(s):+.0f} (95% {elo(s - 1.96 * se):+.0f} .. {elo(s + 1.96 * se):+.0f})"
        print(line)


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary()
    else:
        asyncio.run(run(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))
