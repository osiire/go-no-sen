"""m000 を作る: 元のAobaNNUEの重みを一切変えず、出口(w3,b3)を2つに複製しただけのモデル。
    python learn/make_init.py   -> work/models/m000/nn.bin
"""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(HERE)]
import halfkp768
p, h = halfkp768.read_nn(ROOT / "work/aoba_x/AobaNNUE/eval/nn.bin")
q = dict(p)
q["w3"] = np.vstack([p["w3"], p["w3"]]).astype(np.int8)
q["b3"] = np.array([p["b3"][0], p["b3"][0]], np.int32)
halfkp768.set_heads(2)
out = ROOT / "work/models/m000"; out.mkdir(parents=True, exist_ok=True)
halfkp768.write_nn(out / "nn.bin", q, halfkp768.widen_header(h))
print("wrote", out / "nn.bin")
