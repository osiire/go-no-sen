"""AobaNNUE(halfkp_768x2-16-64)の nn.bin の読み書きと、エンジンと同じ整数計算。

特徴量の作り方(局面 → 38個の番号)は learn/halfkp.py をそのまま使う。
ここで違うのは、変換後の幅(768)と、隠れ層の幅(16, 64)だけ。
"""
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import halfkp  # noqa: E402

DIM, ACTIVE = halfkp.DIM, halfkp.ACTIVE
FT, H1, H2 = 768, 16, 64
HEADS = 1  # 出口の数。2 にすると、先手番用と後手番用の2行(build_aoba_2h.sh のエンジン)
H2_IN = (H1 + 31) // 32 * 32  # エンジンは入力の幅を32の倍数に切り上げて保存する(余りは0)
SHAPES = [("ft_bias", np.int16, (FT,)), ("ft_weight", np.int16, (DIM, FT)), (None, None, None),
          ("b1", np.int32, (H1,)), ("w1", np.int8, (H1, 2 * FT)),
          ("b2", np.int32, (H2,)), ("w2_padded", np.int8, (H2, H2_IN)),
          ("b3", np.int32, (HEADS,)), ("w3", np.int8, (HEADS, H2))]


def set_heads(n):
    """出口の数を切り替える(SHAPES を作り直す)。"""
    global HEADS, SHAPES
    HEADS = n
    SHAPES[-2:] = [("b3", np.int32, (n,)), ("w3", np.int8, (n, H2))]


def widen_header(headers):
    """出口1つのファイルのヘッダを、出口2つ用にする。全体のハッシュは (C+出口数) の部分だけが違う。"""
    c = 0xCC03DAE4
    delta = (c + 1) ^ (c + 2)
    h = int.from_bytes(headers[1], "little") ^ delta
    # ファイルの頭(版 4バイト、ファイル全体のハッシュ 4バイト、...)のハッシュは「変換部 ^ 全体」なので、同じだけ変わる
    head = bytearray(headers[0])
    head[4:8] = (int.from_bytes(head[4:8], "little") ^ delta).to_bytes(4, "little")
    return [bytes(head), h.to_bytes(4, "little")]


def read_nn(path):
    """(パラメータ, ヘッダ)。ヘッダ = [ファイルの頭と変換部のハッシュ, 全体のハッシュ]"""
    data = open(path, "rb").read()
    length = struct.unpack_from("<I", data, 8)[0]
    at = 12 + length + 4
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
    pad = params.pop("w2_padded")
    assert not pad[:, H1:].any(), "padding is not zero"
    params["w2"] = np.ascontiguousarray(pad[:, :H1])
    return params, headers


def write_nn(path, params, headers):
    params = dict(params)
    params["w2_padded"] = np.zeros((H2, H2_IN), np.int8)
    params["w2_padded"][:, :H1] = params.pop("w2")
    with open(path, "wb") as f:
        f.write(headers[0])
        for name, dtype, shape in SHAPES:
            if name is None:
                f.write(headers[1])
                continue
            assert params[name].shape == shape and params[name].dtype == dtype, name
            f.write(np.ascontiguousarray(params[name]).tobytes())


def integer_eval(params, idx, white=None):
    """エンジンの整数計算。idx: (バッチ, 2, 38)。戻り値は出力の生の値(点数はこれを FV_SCALE で割る)。"""
    ft = params["ft_weight"]
    out = []
    for row in idx:
        acc = [(params["ft_bias"] + ft[row[v]].sum(0, dtype=np.int16)).astype(np.int16) for v in range(2)]
        x = np.clip(np.concatenate(acc), 0, 127).astype(np.int32)
        x = np.clip((params["b1"] + params["w1"].astype(np.int32) @ x) >> 6, 0, 127)
        x = np.clip((params["b2"] + params["w2"].astype(np.int32) @ x) >> 6, 0, 127)
        k = 0 if white is None else int(white[len(out)])
        out.append(int(params["b3"][k] + params["w3"][k].astype(np.int32) @ x))
    return np.array(out)
