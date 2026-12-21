"""data/kifu_pick.json から、KIFファイル(web/kifu/*.kifu)、まとめのZIP、ビューア用データ(web/kifu.js)を作る。
  python3 -I gen_kifu.py
KIF は UTF-8(拡張子 .kifu)。各手の下に、先手から見た評価値を「*#評価値=」のコメントで入れる。
序盤8手は評価値なし。評価値は、その手を指した側の探索の値(その手を指した後の局面の評価)。
"""
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
OPENING = 8
NAME = {"P": "歩", "L": "香", "N": "桂", "S": "銀", "G": "金", "B": "角", "R": "飛", "K": "玉",
        "+P": "と", "+L": "成香", "+N": "成桂", "+S": "成銀", "+B": "馬", "+R": "龍"}
ZF, ZR = "１２３４５６７８９", "一二三四五六七八九"
START = "lnsgkgsnl/1r5b1/ppppppppp/9/9/9/PPPPPPPPP/1B5R1/LNSGKGSNL"


def start_board():
    b = {}
    for r, row in enumerate(START.split("/")):
        c = 0
        for ch in row:
            if ch.isdigit():
                c += int(ch)
            else:
                b[(9 - c, r + 1)] = ("b" if ch.isupper() else "w", ch.upper())
                c += 1
    return b


def sq(u):  # "7g" -> (7, 7)
    return int(u[0]), "abcdefghi".index(u[1]) + 1


def score(t):
    if t.startswith("m"):
        return 30000 if int(t[1:]) > 0 else -30000
    return int(t)


def kif(game):
    moves, scores = game["moves"].split(), game["scores"].split()
    sen = [score(t) if i % 2 == 0 else -score(t) for i, t in enumerate(scores)]  # 先手から見た値
    mate = {}
    for i, t in enumerate(scores):
        if t.startswith("m"):
            mate[i] = (int(t[1:]) > 0) == (i % 2 == 0)  # 先手が詰ます側なら True
    board, prev, lines = start_board(), None, []
    win = "先手" if game["winner"] == 0 else "後手"
    lines += ["# KIF形式(UTF-8)", "場所：後の先ルール 自己対局",
              "手合割：平手", "先手：NAGISA_V3.1(1手20万ノード)", "後手：NAGISA_V3.1(1手20万ノード)",
              f"*後の先ルールで、NAGISA_V3.1どうしが指した自己対局(局番号{game['game']})。結果: {win}の勝ち(投了)。",
              "*序盤8手は、同じ序盤を通常ルールと後の先ルールで使うために決めた手で、評価値はない。",
              "*「*#評価値=」は先手から見た評価値(+が先手有利)。±99999は詰みの読み。",
              "手数----指手---------消費時間--"]

    def ev(i):
        if not 0 <= i < len(sen):
            return []
        v = sen[i]
        out = [f"*#評価値={max(-99999, min(99999, v)) if abs(v) < 30000 else (99999 if v > 0 else -99999)}"]
        if i in mate:
            out.append("*詰みを読んでいる(" + ("先手" if (sen[i] > 0) else "後手") + "が詰ます)")
        return out

    for n, u in enumerate(moves, 1):
        color = "b" if n % 2 == 1 else "w"
        if u[1] == "*":
            dst = sq(u[2:4])
            text = f"{ZF[dst[0]-1]}{ZR[dst[1]-1]}{NAME[u[0]]}打"
            board[dst] = (color, u[0])
            prev = dst
        else:
            src, dst = sq(u[0:2]), sq(u[2:4])
            _, kind = board[src]
            promo = u.endswith("+")
            where = "同　" if prev == dst else f"{ZF[dst[0]-1]}{ZR[dst[1]-1]}"
            suffix = "成" if promo else ""
            text = f"{where}{NAME[kind]}{suffix}({src[0]}{src[1]})"
            board.pop(src)
            board[dst] = (color, "+" + kind if promo else kind)
            prev = dst
        lines.append(f"{n:>4} {text}   ( 0:00/00:00:00)")
        if n > OPENING:
            lines += ev(n - OPENING - 1)
    n = len(moves) + 1
    lines.append(f"{n:>4} 投了   ( 0:00/00:00:00)")
    lines += ev(n - OPENING - 1)
    lines.append(f"まで{len(moves)}手で{win}の勝ち")
    return "\n".join(lines) + "\n"


def main():
    games = json.load(open(HERE / "data/kifu_pick.json"))
    out_dir = WEB / "kifu"
    out_dir.mkdir(exist_ok=True)
    for f in out_dir.glob("*"):
        f.unlink()
    meta, files = [], []
    counts = [0, 0]
    for g in games:
        w = g["winner"]
        counts[w] += 1
        fname = f"{'sente' if w == 0 else 'gote'}-win-{counts[w]:02d}-g{g['game']}.kifu"
        (out_dir / fname).write_text(kif(g), encoding="utf-8")
        files.append(fname)
        scores = g["scores"].split()
        sen = [(score(t) if i % 2 == 0 else -score(t)) for i, t in enumerate(scores)]
        meta.append({"file": fname, "game": g["game"], "winner": w, "plies": g["plies"],
                     "moves": g["moves"], "ev": [None] * OPENING + sen})
    readme = ("後の先ルールの自己対局の棋譜(KIF、UTF-8)\n"
              "NAGISA_V3.1どうし、1手20万ノード。先手勝ち20局・後手勝ち20局。\n"
              "終盤まで評価値が偏らなかった対局を選んでいます。\n"
              "各手の下の「*#評価値=」は先手から見た評価値(+が先手有利)。序盤8手は評価値なし。\n"
              "ルールの仕様: https://github.com/osiire/go-no-sen\n")
    with zipfile.ZipFile(out_dir / "go-no-sen-nagisa-kifu.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", readme)
        for fname in files:
            z.write(out_dir / fname, fname)
    (WEB / "kifu.js").write_text("const KIFU=" + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(len(meta), "局", (WEB / "kifu.js").stat().st_size, "bytes", (out_dir / "go-no-sen-nagisa-kifu.zip").stat().st_size, "bytes(zip)")


main()
