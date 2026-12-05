"""HalfKP (halfkp_256x2-32-32) as YaneuraOu reads it: features and the nn.bin file.

Features are built from board.u8 rows (side to move = Black, see data/): for each
of the two viewpoints (side to move first), 81 own-king squares x 1548 "BonaPiece"
numbers; every piece except the kings is one active feature, so there are 38.
"""
import struct

import numpy as np
import torch

PIECES = 1548          # BonaPiece numbers: 90 hand + 18 x 81 board
DIM = 81 * PIECES      # 125388
ACTIVE = 38
# my piece type 1..14 (P L N S G B R K +P +L +N +S +B +R) -> BonaPiece board kind
KIND = [0, 1, 2, 3, 4, 5, 7, -1, 4, 4, 4, 4, 6, 8]
HAND_MAX = [18, 4, 4, 4, 4, 2, 2]
HAND_AT = [(1, 20), (39, 44), (49, 54), (59, 64), (69, 74), (79, 82), (85, 88)]  # (own, other)


def tables(device):
    """Lookup tables used by indices()."""
    # engine square = file * 9 + rank; our index = rank * 9 + (8 - file)
    square = torch.tensor([(8 - i % 9) * 9 + i // 9 for i in range(81)], device=device)
    code = torch.zeros((2, 29), dtype=torch.long, device=device)  # [viewpoint][board code]
    for view in range(2):
        for v in range(1, 29):
            side, piece = (0, v) if v <= 14 else (1, v - 14)
            if KIND[piece - 1] >= 0:
                code[view, v] = 90 + KIND[piece - 1] * 162 + (81 if side != view else 0)
    hand_base, hand_side, hand_type, hand_need = [], [], [], []
    for view in range(2):
        base, side_, type_, need = [], [], [], []
        for side in range(2):
            for t, most in enumerate(HAND_MAX):
                for k in range(most):
                    base.append(HAND_AT[t][int(side != view)] + k)
                    side_.append(side)
                    type_.append(t)
                    need.append(k + 1)
        hand_base.append(base)
        hand_side, hand_type, hand_need = side_, type_, need
    as_tensor = lambda v: torch.tensor(v, device=device)
    return square, code, as_tensor(hand_base), as_tensor(hand_side) * 7 + as_tensor(hand_type), as_tensor(hand_need)


def indices(board, tab):
    """board: (batch, 95) uint8. Returns (batch, 2, 38) long feature indices,
    viewpoint 0 = side to move. Every position must have all 40 pieces."""
    square, code, hand_base, hand_slot, hand_need = tab
    n = len(board)
    squares = board[:, :81].long()
    held = board[:, 81:].long()[:, hand_slot] >= hand_need  # (n, 76): is the k-th piece held
    out = []
    for view in range(2):
        sq = square if view == 0 else 80 - square
        king = sq[(squares == (8 if view == 0 else 22)).to(torch.int8).argmax(1)]
        on_board = (squares > 0) & (squares != 8) & (squares != 22)
        values = torch.cat([code[view][squares] + sq, hand_base[view].expand(n, -1)], 1)
        present = torch.cat([on_board, held], 1)
        # Exactly 38 entries per row are present; a boolean mask keeps row order.
        out.append(values[present].view(n, ACTIVE) + (king * PIECES)[:, None])
    return torch.stack(out, 1)


# --- nn.bin ---------------------------------------------------------------
SHAPES = [("ft_bias", np.int16, (256,)), ("ft_weight", np.int16, (DIM, 256)), (None, None, None),
          ("b1", np.int32, (32,)), ("w1", np.int8, (32, 512)),
          ("b2", np.int32, (32,)), ("w2", np.int8, (32, 32)),
          ("b3", np.int32, (1,)), ("w3", np.int8, (1, 32))]


def read_nn(path):
    """Returns (parameters, header bytes): header = [file header + transformer hash, network hash]."""
    data = open(path, "rb").read()
    length = struct.unpack_from("<I", data, 8)[0]
    at = 12 + length + 4  # version, hash, description, transformer hash
    headers, params = [data[:at]], {}
    for name, dtype, shape in SHAPES:
        if name is None:
            headers.append(data[at:at + 4])
            at += 4
            continue
        count = int(np.prod(shape))
        params[name] = np.frombuffer(data, dtype, count, at).reshape(shape)
        at += count * np.dtype(dtype).itemsize
    assert at == len(data), (at, len(data))
    return params, headers


def write_nn(path, params, headers):
    with open(path, "wb") as f:
        f.write(headers[0])
        for name, dtype, shape in SHAPES:
            if name is None:
                f.write(headers[1])
                continue
            assert params[name].shape == shape and params[name].dtype == dtype, name
            f.write(np.ascontiguousarray(params[name]).tobytes())


def integer_eval(params, idx):
    """The engine's integer arithmetic. idx: (batch, 2, 38) numpy. Returns the raw
    output (the score is this divided by FV_SCALE, rounded toward zero)."""
    ft = params["ft_weight"]
    out = []
    for row in idx:
        acc = [(params["ft_bias"] + ft[row[v]].sum(0, dtype=np.int16)).astype(np.int16) for v in range(2)]
        x = np.clip(np.concatenate(acc), 0, 127).astype(np.int32)
        x = np.clip((params["b1"] + params["w1"].astype(np.int32) @ x) >> 6, 0, 127)
        x = np.clip((params["b2"] + params["w2"].astype(np.int32) @ x) >> 6, 0, 127)
        out.append(int(params["b3"][0] + params["w3"][0].astype(np.int32) @ x))
    return np.array(out)
