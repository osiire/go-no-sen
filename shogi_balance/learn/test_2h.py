"""出口2つのエンジンの検査: 元の重みの出口を複製して、先手番・後手番の局面の点数が python と完全一致するか。"""
import subprocess, sys
from pathlib import Path
import numpy as np, torch
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(HERE)]
import halfkp, halfkp768
src = ROOT / "work/aoba_x/AobaNNUE/eval/nn.bin"
p, h = halfkp768.read_nn(src)
out = Path(sys.argv[1]); out.mkdir(exist_ok=True)
h2 = halfkp768.widen_header(h)
halfkp768.set_heads(2)
q = dict(p); q["w3"] = np.vstack([p["w3"], -p["w3"] // 2 + 3]).astype(np.int8); q["b3"] = np.array([p["b3"][0], p["b3"][0] // 2 + 100], np.int32)
halfkp768.write_nn(out / "nn.bin", q, h2)
board = np.memmap(ROOT / "deps/relabel_s5/dataset/board.u8", np.uint8, "r").reshape(-1, 95)
rows = np.array(board[::len(board) // 300][:300])
# ランダムに半分を後手番として扱う: 盤を180度回して色を入れ替え、SFEN の手番を w にする
sys.path.insert(0, str(HERE)); from rows import row_to_sfen
rng = np.random.default_rng(1); white = rng.random(len(rows)) < 0.5
sfens = []
for r, w in zip(rows, white):
    s = row_to_sfen(r)  # 正規化済み(手番=先手)の局面として、そのまま SFEN にし、後手番なら手番 w にして盤を回す
    if w:
        parts = s.split(); parts[1] = "w"; s = " ".join(parts)
    sfens.append(s)
# 後手番の局面は「正規化行 = 盤を回したもの」。SFEN は回さず手番だけを w にすると別の局面になるので、行の側を作り直す
import convert
cells_rows = []
for s in sfens:
    cells, hands, wh = convert.parse(s)
    if wh:
        cells = [0 if v == 0 else (v + 14 if v <= 14 else v - 14) for v in cells[::-1]]; hands = hands[::-1]
    cells_rows.append(np.array(cells + hands[0] + hands[1], np.uint8))
nb = np.stack(cells_rows)
idx = halfkp.indices(torch.from_numpy(nb), halfkp.tables("cpu")).numpy()
raw = halfkp768.integer_eval(q, idx, white.astype(int)); want = np.sign(raw) * (np.abs(raw) // 40)
cmd = [f"setoption name EvalDir value {out.resolve()}", "setoption name FV_SCALE value 40", "setoption name BookFile value no_book", "isready"]
for s in sfens: cmd += ["position sfen " + s, "eval"]
o = subprocess.run([ROOT / "work/yo_v900_aoba_2h"], cwd=ROOT / "work", input="usi\n" + "\n".join(cmd) + "\nquit\n", capture_output=True, text=True).stdout
got = np.array([int(l.split()[-1]) for l in o.splitlines() if l.startswith("info string static")])
assert len(got) == len(sfens), (len(got), o[-500:])
print("white-to-move", int(white.sum()), "of", len(white), " exact", int((got == want).sum()), "max diff", int(np.abs(got - want).max()))
