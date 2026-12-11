"""つようら王(SFNN_ka2_4096_8_64_progress8)の nn.bin の層の組(進行度の段階ごとに8組)を、
「進行度 x 手番の色」の16組にする。組 i の複製を (2i: 先手番用, 2i+1: 後手番用) に置く(最初は同じ評価)。
usage: sfnn_two_heads.py <入力のフォルダ> <出力のフォルダ>   (nn.bin 以外の eval_options.txt, progress.bin などはコピー)
エンジンは patches/yaneuraou-996git-experimental/0004-*.patch を当てたもの(kLayerStacks = 16、組の選び方が 進行度*2+(後手番))。
層の組1つの大きさ(先頭にハッシュ4バイト): fc_0(8x4096 int8 + 8 int32) + fc_1(64x32 int8 + 64 int32) + fc_2(1x64 int8 + 1 int32)
"""
import shutil, sys
from pathlib import Path

STACK = 4 + (8 * 4096 + 8 * 4) + (64 * 32 + 64 * 4) + (1 * 64 + 4)  # 35176(先頭の4バイトは組のハッシュ)
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)
for f in src.iterdir():
    if f.name != "nn.bin" and f.is_file(): shutil.copy(f, dst / f.name)
d = (src / "nn.bin").read_bytes()
head, tail = d[:-8 * STACK], d[-8 * STACK:]
out = bytearray(head)
for i in range(8):
    s = tail[i * STACK:(i + 1) * STACK]
    out += s + s
(dst / "nn.bin").write_bytes(bytes(out))
print(f"入力 {len(d)} バイト → 出力 {len(out)} バイト(層の組 {STACK} バイト x 16)")
