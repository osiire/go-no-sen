"""AobaNNUE を出発点に、案2の自己対局データで学び直す(出口は先手番用・後手番用の2つ)。

    python learn/train.py --data gen1 [gen2 ...] --tag g1 [--epochs 3] [--lr 3e-4] [--init <nn.bin>]

- 重みは元の nn.bin(整数)を小数にして読み込み、出口は2つとも元の出口で初期化する。
- 計算は、エンジンの整数計算と同じ丸めを通す(train_halfkp.py と同じ方式)。
- 目標: λ*sigmoid(探索の点/600) + (1-λ)*結果(0/0.5/1)。結果が不明(-1)の局面は点だけ。
- 出力: work/models/<tag>/nn.bin (出口2つ。エンジンは build_aoba_2h.sh の yo_v900_aoba_2h)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE)]
import halfkp  # noqa: E402
import halfkp768 as hk  # noqa: E402

SCALE, FV = 600.0, 40
OUT_MAX = 127 * 127 / (SCALE * FV)


def rounded(v, scale):
    return v + (torch.round(v * scale) / scale - v).detach()


class Net(nn.Module):
    def __init__(self, params):
        super().__init__()
        f = lambda a, d: torch.tensor(a.astype(np.float32) / d)
        self.ft = nn.Parameter(f(params["ft_weight"], 127))
        self.bias = nn.Parameter(f(params["ft_bias"], 127))
        self.w1 = nn.Parameter(f(params["w1"], 64)); self.b1 = nn.Parameter(f(params["b1"], 127 * 64))
        self.w2 = nn.Parameter(f(params["w2"], 64)); self.b2 = nn.Parameter(f(params["b2"], 127 * 64))
        k = SCALE * FV / 127
        self.w3 = nn.Parameter(f(params["w3"], k).repeat(2, 1)); self.b3 = nn.Parameter(f(params["b3"], SCALE * FV).repeat(2))

    def forward(self, idx, white):
        acc = nn.functional.embedding_bag(idx.reshape(-1, hk.ACTIVE), rounded(self.ft, 127), mode="sum") + rounded(self.bias, 127)
        x = acc.reshape(len(idx), 2 * hk.FT).clamp(0, 1)
        for w, b in ((self.w1, self.b1), (self.w2, self.b2)):
            y = nn.functional.linear(x, rounded(w, 64), rounded(b, 127 * 64)).clamp(0, 1)
            x = y + (torch.floor(y * 127 + 1e-3) / 127 - y).detach()
        out = nn.functional.linear(x, rounded(self.w3, SCALE * FV / 127), rounded(self.b3, SCALE * FV))  # (n, 2)
        return out.gather(1, white[:, None].long()).squeeze(1)

    @torch.no_grad()
    def clip(self):
        self.w1.clamp_(-127 / 64, 127 / 64); self.w2.clamp_(-127 / 64, 127 / 64); self.w3.clamp_(-OUT_MAX, OUT_MAX)
        self.ft.clamp_(-250, 250)


def export(net, path, headers):
    q = lambda v, s, d: np.rint(v.detach().cpu().numpy() * s).clip(np.iinfo(d).min, np.iinfo(d).max).astype(d)
    params = {"ft_bias": q(net.bias, 127, np.int16), "ft_weight": q(net.ft, 127, np.int16),
              "b1": q(net.b1, 127 * 64, np.int32), "w1": q(net.w1, 64, np.int8),
              "b2": q(net.b2, 127 * 64, np.int32), "w2": q(net.w2, 64, np.int8),
              "b3": q(net.b3, SCALE * FV, np.int32), "w3": q(net.w3, SCALE * FV / 127, np.int8)}
    hk.write_nn(path, params, headers)
    return params


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", nargs="+", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--init", default=str(ROOT / "work/aoba_x/AobaNNUE/eval/nn.bin"))
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch", type=int, default=16384)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--lambda_", type=float, default=0.7)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--only_head", action="store_true", help="出口層(w3,b3)だけを学習し、ほかは元の重みのまま固定する")
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    out = ROOT / "work/models" / a.tag
    out.mkdir(parents=True, exist_ok=True)
    dev = "cuda"
    cat = lambda name, dt, shape=None: np.concatenate([np.fromfile(ROOT / f"work/{d}_data/{name}", dt) for d in a.data])
    board = torch.from_numpy(cat("board.u8", np.uint8).reshape(-1, 95)).to(dev)
    score = torch.from_numpy(cat("score.i32", np.int32).astype(np.float32)).to(dev)
    result = torch.from_numpy(cat("result.i8", np.int8)).to(dev)
    side = torch.from_numpy(cat("side.u8", np.uint8)).to(dev)
    split = torch.from_numpy(cat("split.u8", np.uint8)).to(dev)
    tr, va = torch.nonzero(split == 0).squeeze(1), torch.nonzero(split == 1).squeeze(1)
    target = torch.sigmoid(score / SCALE)
    target = torch.where(result >= 0, a.lambda_ * target + (1 - a.lambda_) * result.float() / 2, target)
    print(f"train {len(tr)}  val {len(va)}  white-to-move {side.float().mean():.3f}", flush=True)
    params, headers = hk.read_nn(a.init)
    net = Net(params).to(dev)
    tab = halfkp.tables(dev)
    run = lambda i: net(halfkp.indices(board[i], tab), side[i])

    def val_error():
        with torch.no_grad():
            p = torch.cat([torch.sigmoid(run(va[s:s + (1 << 15)])) for s in range(0, len(va), 1 << 15)])
        t = torch.sigmoid(score[va] / SCALE)
        r = result[va]
        return ((p - t).square().mean().item(), (p - target[va]).square().mean().item(),
                ((p - t).square()[side[va] == 1].mean().item()), ((p - t).square()[side[va] == 0].mean().item()))

    print("start  val mse vs score / vs target / gote-to-move / sente-to-move:", [round(x, 5) for x in val_error()], flush=True)
    if a.only_head:
        for n_, p_ in net.named_parameters():
            p_.requires_grad_(n_ in ("w3", "b3"))
    opt = torch.optim.AdamW([p_ for p_ in net.parameters() if p_.requires_grad], lr=a.lr, weight_decay=0.0)
    steps = len(tr) // a.batch
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps * a.epochs)
    t0, hist = time.time(), []
    for ep in range(a.epochs):
        perm = tr[torch.randperm(len(tr), device=dev)]
        for s in range(steps):
            i = perm[s * a.batch:(s + 1) * a.batch]
            loss = (torch.sigmoid(run(i)) - target[i]).square().mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step(); sched.step(); net.clip()
        e = val_error(); hist.append(e)
        print(f"epoch {ep + 1}: val {[round(x, 5) for x in e]}  {time.time() - t0:.0f}s", flush=True)
    hk.set_heads(2)
    params = export(net, out / "nn.bin", hk.widen_header(headers))
    # 整数で書き出した重みが、小数の計算と近いか(検証の先頭500局面)
    with torch.no_grad():
        i = va[:500]
        raw = hk.integer_eval(params, halfkp.indices(board[i], tab).cpu().numpy(), side[i].cpu().numpy())
        d = np.abs(np.sign(raw) * (np.abs(raw) // FV) - (run(i) * SCALE).cpu().numpy())
    res = {"tag": a.tag, "data": a.data, "train": len(tr), "epochs": a.epochs, "lr": a.lr, "history": hist,
           "quant_median_cp": float(np.median(d)), "quant_max_cp": float(d.max()), "seconds": round(time.time() - t0)}
    json.dump(res, open(out / "result.json", "w"))
    print(json.dumps(res), flush=True)


if __name__ == "__main__":
    main()
