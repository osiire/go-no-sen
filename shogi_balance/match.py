"""後手の特典ルールで、同じAI(やねうら王 + 水匠5)どうしを指させる。

    python match.py openings                     通常ルールで序盤(8手)を作る
    python match.py play <rule> <games> <nodes>  rule = normal | case1 | case2
    python match.py summary
"""
import asyncio
import collections
import glob
import json
import os
import random
import sys
from pathlib import Path

import cshogi

import loose_board

HERE = Path(__file__).resolve().parent
ENGINE = HERE / "work/yo_bonus"
EVAL = HERE / "deps/suisho5"
CPUS = [int(c) for c in os.environ.get("CPUS", "16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31").split()]
MAX_PLY = 320


class Engine:
    async def start(self, rule, cpu, multipv=1):
        self.p = await asyncio.create_subprocess_exec(
            "taskset", "-c", str(cpu), "nice", str(ENGINE), cwd=HERE / "work",
            env=dict(os.environ, BONUS_RULE=rule), stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, limit=1 << 20)
        self.send("usi")
        await self.until("usiok")
        for option in ("BookFile value no_book", "Threads value 1", "USI_Hash value 128",
                       f"MaxMovesToDraw value {MAX_PLY}", f"EvalDir value {EVAL}", "FV_SCALE value 24",
                       f"MultiPV value {multipv}"):
            self.send("setoption name " + option)
        self.send("isready")
        await self.until("readyok")

    def send(self, line):
        self.p.stdin.write((line + "\n").encode())

    async def until(self, key, lines=None, timeout=120):
        while True:
            line = await asyncio.wait_for(self.p.stdout.readline(), timeout)
            if not line:
                raise RuntimeError("engine exited")
            text = line.decode(errors="replace").strip()
            if lines is not None:
                lines.append(text)
            if text.startswith(key):
                return text

    async def stop(self):
        if self.p.returncode is None:
            self.p.kill()
            await self.p.wait()


async def make_openings(count=1000, plies=8):
    out = []
    seen = set()

    async def worker(cpu, seed):
        rng = random.Random(seed)
        e = Engine()
        await e.start("normal", cpu, multipv=5)
        while len(out) < count:
            moves = []
            for _ in range(plies):
                e.send("position startpos moves " + " ".join(moves))
                e.send("go nodes 30000")
                lines = []
                await e.until("bestmove", lines)
                best = {}
                for t in (x.split() for x in lines if x.startswith("info") and " pv " in x and " cp " in x):
                    k = int(t[t.index("multipv") + 1]) if "multipv" in t else 1
                    best[k] = (int(t[t.index("cp") + 1]), t[t.index("pv") + 1])
                top = max(s for s, _ in best.values())
                moves.append(rng.choice([m for _, (s, m) in sorted(best.items()) if s >= top - 40]))
            line = " ".join(moves)
            board = cshogi.Board()
            for m in moves:
                board.push_usi(m)
            key = board.sfen().rsplit(" ", 1)[0]
            if key not in seen and len(out) < count:
                seen.add(key)
                out.append(line)
        await e.stop()

    await asyncio.gather(*(worker(c, i) for i, c in enumerate(CPUS)))
    (HERE / "openings.txt").write_text("\n".join(out) + "\n")
    print(len(out), "openings")


def repetition(history):
    """4回目の同一局面。None / "draw" / 負ける側(0=先手, 1=後手)"""
    where = [i for i, (k, _) in enumerate(history) if k == history[-1][0]]
    if len(where) < 4:
        return None
    for parity in (0, 1):
        idx = [i for i in range(where[0] + 1, len(history)) if (i - 1) % 2 == parity]
        if idx and all(history[i][1] for i in idx):
            return parity
    return "draw"


async def play(rule, opening, cpu, nodes, record):
    """戻り値: (勝者 0=先手/1=後手/None, 理由, 手数)"""
    engines = [Engine(), Engine()]
    try:
        for e in engines:
            await e.start(rule, cpu)
            e.send("usinewgame")
        # 案1は玉を取れる形になり cshogi が落ちるので、自前の盤を使う
        loose = rule == "case1"
        board = loose_board.Board() if loose else cshogi.Board()

        def key():
            return board.key() if loose else board.sfen().rsplit(" ", 1)[0]

        moves = record
        moves += opening.split()
        history = [(key(), False)]
        for m in moves:
            board.push_usi(m)
            history.append((key(), board.is_check()))
        while len(moves) < MAX_PLY:
            side = board.turn
            e = engines[side]
            e.send("position startpos moves " + " ".join(moves))
            e.send(f"go nodes {nodes}")
            lines = []
            best = (await e.until("bestmove", lines)).split()[1]
            if any("Illegal" in x for x in lines):
                raise RuntimeError("engine rejected a move: " + " ".join(moves))
            mated = not loose and board.is_check() and not list(board.legal_moves)
            if best == "resign":
                return 1 - side, "mate" if mated else "resign", len(moves)
            if best == "win":
                if loose:
                    return side, "kingcap" if board.king_attacked(1 - side) else "declaration", len(moves)
                if rule == "case2" and side == 1 and mated:
                    return 1, "bonus", len(moves)
                if board.is_nyugyoku():
                    return side, "declaration", len(moves)
                raise RuntimeError("false win: " + " ".join(moves))
            if not loose and not board.is_legal(board.move_from_usi(best)):
                raise RuntimeError(f"illegal move {best}: " + " ".join(moves))
            board.push_usi(best)
            moves.append(best)
            history.append((key(), board.is_check()))
            r = repetition(history)
            if r == "draw":
                return None, "repetition", len(moves)
            if r is not None:
                return 1 - r, "perpetual", len(moves)
        return None, "max moves", len(moves)
    finally:
        for e in engines:
            await e.stop()


async def run(rule, games, nodes):
    openings = (HERE / "openings.txt").read_text().splitlines()
    assert games <= len(openings)
    out = HERE / f"results/{rule}_{nodes}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = {json.loads(x)["game"] for x in out.read_text().splitlines()} if out.exists() else set()
    queue = [g for g in range(games) if g not in done]

    async def worker(cpu):
        while queue:
            game = queue.pop(0)
            moves = []
            try:
                winner, reason, plies = await play(rule, openings[game], cpu, nodes, moves)
            except Exception as e:
                print(f"FAILURE rule {rule} game {game}: {type(e).__name__}: {e}", flush=True)
                continue
            with open(out, "a") as f:
                f.write(json.dumps({"game": game, "winner": winner, "reason": reason, "plies": plies,
                                    "moves": " ".join(moves)}) + "\n")

    await asyncio.gather(*(worker(c) for c in CPUS))


def summary():
    for path in sorted(p for r in ("normal", "case1", "case2") for p in glob.glob(str(HERE / f"results/{r}_*.jsonl"))):
        rows = [json.loads(x) for x in open(path)]
        n = len(rows)
        w = collections.Counter(r["winner"] for r in rows)
        decided = w[0] + w[1]
        share = w[0] / decided if decided else 0
        err = 1.96 * (share * (1 - share) / decided) ** 0.5 if decided else 0
        how = collections.Counter(f"{ {0: 'sente', 1: 'gote', None: 'draw'}[r['winner']]}:{r['reason']}" for r in rows)
        print(f"{Path(path).stem:16} n={n:4} sente={w[0]/n:6.1%} gote={w[1]/n:6.1%} draw={w[None]/n:5.1%} "
              f"sente_share={share:.1%}±{err:.1%} plies={sum(r['plies'] for r in rows)/n:.0f}")
        print("   ", dict(sorted(how.items())))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "openings":
        asyncio.run(make_openings())
    elif cmd == "play":
        asyncio.run(run(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
    else:
        summary()
