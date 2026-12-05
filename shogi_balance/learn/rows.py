"""前回の学習データの行(95バイト、手番=先手に正規化)をSFENに戻す。以前の selfplay_worker.py から写した。"""

LETTERS = "PLNSGBRK"
PROMOTED = {9: 1, 10: 2, 11: 3, 12: 4, 13: 6, 14: 7}


def row_to_sfen(row):
    """A canonical dataset row (side to move = Black) as an SFEN string."""
    ranks = []
    for r in range(9):
        text, empty = "", 0
        for v in row[r * 9:r * 9 + 9]:
            if v == 0:
                empty += 1
                continue
            if empty:
                text, empty = text + str(empty), 0
            white = v > 14
            t = int(v) - 14 if white else int(v)
            letter = LETTERS[PROMOTED.get(t, t) - 1]
            text += ("+" if t in PROMOTED else "") + (letter.lower() if white else letter)
        ranks.append(text + (str(empty) if empty else ""))
    hand = ""
    for color in (0, 1):
        for i in (6, 5, 4, 3, 2, 1, 0):  # R B G S N L P
            n = int(row[81 + color * 7 + i])
            if n:
                letter = LETTERS[i] if color == 0 else LETTERS[i].lower()
                hand += (str(n) if n > 1 else "") + letter
    return f"{'/'.join(ranks)} b {hand or '-'} 1"
