# 後の先(ごのせん)ルール / Go-no-sen Rule

版 / Version: 草稿 v0.2 (Draft), 2026-12-02

---

# 日本語

**後の先(ごのせん)**。武道で、相手に先に攻めさせてから返して勝つ意味。後手だけが最後に特典を持ち、先手有利を打ち消す。

## ルール
基本は通常の将棋と同じ。ただし、**後手が詰まされたとき**(後手番で、王手がかかっていて、合法手がない)だけ、次のとおり進める。先手が詰まされたときは、通常どおり先手の負け。

1. 先手が、盤上の駒で後手玉を取る。取り方が複数あれば、先手が選ぶ。(これは先手が2手連続で指す事に注意。詰ました手と、この玉を取る手。王手放置を回避するため。)
   取った後手玉は盤から除かれ、持ち駒にはならない。玉を打つ手はないので、後手玉が盤上に戻ることはない。
2. 後手、先手、後手の順に、1手ずつ指す。
3. この間に後手が先手玉を取れたら**後手の勝ち**。取れなければ**先手の勝ち**。

この間の指し方は次のとおり。
- 後手は玉がないので、王手放置の制約を受けない。打ち歩詰めは禁止のまま。
- 先手は、自玉を取られない手を指す。そのような手がなければ取られる。
- 手数制限がある場合、この間の手は手数に数えない。手数は、後手が詰まされるまでの通常の手に対して数える。

---

# English

**Go-no-sen** (後の先, "the counter after the opponent's attack"). A martial-arts term: let the opponent attack first, then answer and win. Only Gote (the second player) gets a final bonus, which offsets Sente's (the first player's) advantage.

## Rule
Basically standard shogi, except when **Gote is checkmated** (Gote to move, in check, no legal move), which proceeds as follows. If Sente is checkmated, Sente loses as usual.

1. Sente captures Gote's king with a board piece. If there are several captures, Sente chooses. (Note: Sente moves twice in a row here: the mating move, then this capture. This is so that Gote is no longer bound by the check restriction.)
   The captured king is simply removed from the board and does not become a piece in hand. No one can drop a king, so Gote's king never returns to the board.
2. Gote, Sente, and Gote then each play one move, in that order.
3. If Gote captures Sente's king during this sequence, **Gote wins**. Otherwise **Sente wins**.

During this sequence:
- Gote has no king, so Gote is not bound by the check restrictions. Pawn-drop mate remains forbidden.
- Sente plays a move that leaves Sente's king safe. If there is none, the king is captured.
- If there is a move limit, these moves do not count toward it. Only the ordinary moves up to Gote being checkmated are counted.
