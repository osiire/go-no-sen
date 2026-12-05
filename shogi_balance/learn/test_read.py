"""AobaNNUE の nn.bin を読み、整数計算がエンジンの静的な点数と一致するか確かめる。
    python learn/test_read.py [局面数]    (work/yo_v900_aoba_eval が必要)
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE)]
import halfkp  # noqa: E402
import halfkp768  # noqa: E402
from rows import row_to_sfen  # noqa: E402

count = int(sys.argv[1]) if len(sys.argv) > 1 else 500
directory = ROOT / "work/aoba_x/AobaNNUE/eval"
params, _ = halfkp768.read_nn(directory / "nn.bin")
board = np.memmap(ROOT / "deps/relabel_s5/dataset/board.u8", np.uint8, "r").reshape(-1, 95)
rows = np.array(board[::max(1, len(board) // count)][:count])
idx = halfkp.indices(torch.from_numpy(rows), halfkp.tables("cpu")).numpy()
raw = halfkp768.integer_eval(params, idx)
want = np.sign(raw) * (np.abs(raw) // 40)
commands = [f"setoption name EvalDir value {directory}", "setoption name FV_SCALE value 40",
            "setoption name BookFile value no_book", "setoption name Threads value 1",
            "setoption name USI_Hash value 16", "isready"]
for row in rows:
    commands += ["position sfen " + row_to_sfen(row), "eval"]
engine = subprocess.Popen([ROOT / "work/yo_v900_aoba_eval"], cwd=ROOT / "work", text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
out, _ = engine.communicate("usi\n" + "\n".join(commands) + "\nquit\n", timeout=600)
got = np.array([int(l.split()[-1]) for l in out.splitlines() if l.startswith("info string static")])
assert len(got) == len(rows), (len(got), len(rows))
diff = np.abs(got - want)
print(f"{len(rows)} positions: exact {int((diff == 0).sum())}, max difference {diff.max()}, median |score| {np.median(np.abs(got)):.0f}")
print("first 8 engine:", got[:8].tolist(), " python:", want[:8].tolist())
sys.exit(1 if diff.max() else 0)
