// bonus.h の盤の試験
#include <cstdio>
#include "bonus.h"
using namespace Bonus;
static int fails;
static void expect(bool b, const char* name) { std::printf("%s %s\n", b ? "ok  " : "FAIL", name); fails += !b; }
static Board empty() { Board b; std::memset(&b, 0, sizeof b); return b; }
static long long perft(const Board& b, int c, int d) {
    long long n = 0;
    each_move(b, c, [&](const Mv& m) {
        Board q = make(b, c, m);
        if (!attacked(q, find_king(q, c), c ^ 1)) n += d == 1 ? 1 : perft(q, c ^ 1, d - 1);
        return false;
    });
    return n;
}
int main() {
    // 平手の初期局面から手の数を数える(30, 900, 25470, 719731)
    Board s = empty();
    const int back[9] = {L, N, S, G, K, G, S, N, L};
    for (int f = 0; f < 9; f++) {
        s.bd[f] = -back[f]; s.bd[72 + f] = back[f];
        s.bd[18 + f] = -P; s.bd[54 + f] = P;
    }
    // f は筋番号-1(1筋が0)。後手の飛は8二、角は2二。先手の角は8八、飛は2八
    s.bd[9 + 7] = -R; s.bd[9 + 1] = -B; s.bd[63 + 7] = B; s.bd[63 + 1] = R;
    long long want[4] = {30, 900, 25470, 719731};
    for (int d = 1; d <= 4; d++) expect(perft(s, 0, d) == want[d - 1], "perft from start");
    // 玉は隅。後手の持ち駒の金打ちで受けなしになる形
    Board b = empty();
    b.bd[0] = -K; b.bd[9] = G; b.bd[80] = K; b.bd[63] = -R;  // 後手飛は先手玉の1段上の横利き
    expect(!attacked(b, 80, 1), "sente king safe");
    expect(!gote_bonus_wins(b), "no gold in hand: sente wins");
    b.hand[1][G] = 1;
    expect(gote_bonus_wins(b), "gold drop: gote wins");
    // case1: 後手の飛が先手玉に当たっている間は、安全な取り方がない
    Board c = empty();
    c.bd[0] = -K; c.bd[9] = G; c.bd[80] = K;
    expect(sente_can_capture_safely(c), "safe capture");
    c.bd[72] = -R;
    expect(!sente_can_capture_safely(c), "unsafe capture");
    // 仕様v0.2: 先手の唯一の玉取りが自玉をさらす(金が横の飛にピンされている) → 後手が直接先手玉を取る
    Board d = empty();
    d.bd[0] = -K; d.bd[10] = G; d.bd[11] = K; d.bd[17] = -R;
    expect(gote_bonus_wins(d), "pinned capture: gote captures sente king directly");
    // 打ち歩詰めは反則。後手の勝ち筋が歩打ちだけなら先手の勝ち、金打ちなら後手の勝ち
    Board e = empty();
    e.bd[0] = -K; e.bd[9] = G; e.bd[80] = K; e.bd[79] = P; e.bd[70] = P; e.bd[61] = -S;
    e.hand[1][P] = 1;
    expect(!gote_bonus_wins(e), "pawn-drop mate is illegal: sente wins");
    e.hand[1][G] = 1;
    expect(gote_bonus_wins(e), "gold-drop mate is legal: gote wins");
    return fails != 0;
}
