# 後の先(ごのせん)ルール / Go-no-sen Rule

版 / Version: v1.0, 2026-12-21(最初に公開した版は「初期版」。[`../shogi_balance/shoki/`](../shogi_balance/shoki/))

---

# 日本語

**後の先(ごのせん)**。武道で、相手に先に攻めさせてから返して勝つ意味。後手だけが最後に特典を持ち、先手有利を打ち消す。

## ルール
基本は通常の将棋と同じ。ただし、**後手が詰まされたとき**(後手番で、王手がかかっていて、合法手がない)だけ、次のとおり決める。先手が詰まされたときは、通常どおり先手の負け。

1. 後手が、**王手を無視して**1手指せる。ただし玉は動かせない(玉はすでに詰まされているので)。玉以外の駒の、盤上の手か持ち駒を打つ手を、通常の駒の動きで指す。打ち歩詰め・二歩・行き所のない駒は、通常どおり反則。
2. その手で、先手玉が**後手玉以外の駒**に王手され、先手に王手を外す手(玉を逃がす、王手の駒を取る、合駒をする)がなければ、先手玉を詰ませたことになり、**後手の勝ち**。そうでなければ**先手の勝ち**。

後手が動かした駒のために、後手玉の前をふさいでいた線が開いて、先手玉が王手される(開き王手)のも認める。後手玉の利きは、盤に残っている。

手数制限がある場合、この間の手は手数に数えない。

### 補足
- 詰まされた後手には、通常の将棋では合法手がない。後の先は、そこで王手放置の1手を指す権利を後手に与える。先手は2手指さない(初期版では、先手が後手玉を取る手があった)。
- 後手が先手玉を直接取る手はない。後手玉に王手をかけた先手の手は合法手なので、その時点で先手玉は、後手のどの駒にも取られる位置にない。

---

# English

**Go-no-sen** (後の先, "the counter after the opponent's attack"). A martial-arts term: let the opponent attack first, then answer and win. Only Gote (the second player) gets a final bonus, which offsets Sente's (the first player's) advantage.

## Rule
Basically standard shogi, except when **Gote is checkmated** (Gote to move, in check, no legal move). If Sente is checkmated, Sente loses as usual.

1. Gote may play **one move, ignoring the check**, with any piece **except the king** (the king is already mated and does not move). The move is a board move or a drop of the piece type's usual kind. Pawn-drop mate, double pawns and dead-end pieces stay illegal.
2. If after that move Sente's king is attacked by a piece **other than Gote's king**, and Sente has no move that removes the check (move the king, capture the checking piece, or interpose), Sente is checkmated and **Gote wins**. Otherwise **Sente wins**.

A move by a Gote piece that opens a line (a discovered check) is allowed. Gote's king stays on the board and keeps its attacks.

If there is a move limit, this move does not count toward it.

### Notes
- A checkmated Gote has no legal move in ordinary shogi. Go-no-sen gives Gote the right to play one check-ignoring move at that point. Sente never moves twice (in the initial version, Sente captured Gote's king first).
- Gote can never capture Sente's king directly: Sente's mating move was legal, so Sente's king is not attacked at that moment.
