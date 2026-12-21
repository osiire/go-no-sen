// Go-no-sen rule (Gote's last-move bonus): a rule experiment to offset Sente's first-move advantage.
// Selected at run time by the environment variable BONUS_RULE=normal|case2 (default: normal).
//   normal: ordinary shogi.
//   case2 : the "Go-no-sen" rule. If Gote is checkmated, Sente captures Gote's king, then Gote, Sente and
//           Gote each play one move; if Gote captures Sente's king on that last move, Gote wins, otherwise
//           Sente wins. During the sequence Gote has no king, so leaving a check is allowed; double pawns,
//           dead-end pieces and pawn-drop mate stay illegal.
//   case1 : an abandoned variant, kept for experiments.
// This header is only the referee: a small self-contained board that keeps working after a king is gone.
// The search side is in the next patch.
//
// 後手の特典ルール(先手有利を打ち消す実験)。環境変数 BONUS_RULE で選ぶ。
//   normal : 通常の将棋
//   case1  : 王手放置は自由。後手玉が取られた直後に後手が先手玉を取れれば後手勝ち
//   case2  : 王手放置は反則。後手が詰まされたら先手が玉を取り、後手の一手、
//            先手の一手のあと、後手が先手玉を取れれば後手勝ち(後手2手目)
// 先手=BLACK、後手=WHITE。仕様は ../docs/go-no-sen-rule.md。case2 の特典中の後手は
// 玉がないので王手放置の制約なし。二歩・行き所のない駒・打ち歩詰めは禁止のまま。
#ifndef SHOGI_BONUS_H
#define SHOGI_BONUS_H
#include <cstdlib>
#include <cstring>
#include <initializer_list>

namespace Bonus {

inline int read_rule() {
    const char* e = std::getenv("BONUS_RULE");
    if (!e || !std::strcmp(e, "normal")) return 0;
    if (!std::strcmp(e, "case1")) return 1;
    if (!std::strcmp(e, "case2")) return 2;
    std::abort();
}
inline const int RULE = read_rule();

// ---- 玉が盤から消えた後も扱える、小さな盤 ----
// 駒の番号はやねうら王の PieceType と同じ。先手は正、後手は負。r=0 が一段目。
enum { P = 1, L, N, S, B, R, G, K, PP, PL, PN, PS, H, D };
struct Board {
    signed char bd[81];     // r*9+f
    unsigned char hand[2][8];
};
struct Mv { signed char from, to, piece, promo; };

struct Dir { int n; signed char d[10][3]; };  // dr, df, 走り
inline const Dir* dirs() {
    static const struct T {
        Dir t[15];
        T() {
            std::memset(t, 0, sizeof t);
            auto add = [&](int p, int dr, int df, int sl) {
                Dir& x = t[p];
                x.d[x.n][0] = dr; x.d[x.n][1] = df; x.d[x.n][2] = sl; x.n++;
            };
            const int orth[4][2] = {{-1,0},{1,0},{0,-1},{0,1}}, diag[4][2] = {{-1,-1},{-1,1},{1,-1},{1,1}};
            const int gold[6][2] = {{-1,-1},{-1,0},{-1,1},{0,-1},{0,1},{1,0}};
            add(P,-1,0,0); add(L,-1,0,1); add(N,-2,-1,0); add(N,-2,1,0);
            add(S,-1,0,0); for (auto& d : diag) add(S,d[0],d[1],0);
            for (int p : {G, PP, PL, PN, PS}) for (auto& d : gold) add(p,d[0],d[1],0);
            for (auto& d : diag) { add(B,d[0],d[1],1); add(H,d[0],d[1],1); add(K,d[0],d[1],0); add(D,d[0],d[1],0); }
            for (auto& d : orth) { add(R,d[0],d[1],1); add(D,d[0],d[1],1); add(K,d[0],d[1],0); add(H,d[0],d[1],0); }
        }
    } table;
    return table.t;
}

inline int find_king(const Board& b, int c) {
    int k = c ? -K : K;
    for (int i = 0; i < 81; i++)
        if (b.bd[i] == k) return i;
    return -1;
}

// 色 c の駒が sq に利いているか。skip に動かした駒の事情はない(盤をそのまま読む)
inline bool attacked(const Board& b, int sq, int c) {
    const Dir* D_ = dirs();
    int sgn = c ? -1 : 1, r0 = sq / 9, f0 = sq % 9;
    // 桂
    for (int df : {-1, 1}) {
        int r = r0 + 2 * sgn, f = f0 + df;
        if (r >= 0 && r < 9 && f >= 0 && f < 9 && b.bd[r * 9 + f] == sgn * N) return true;
    }
    // 8方向にたどる
    for (int dr = -1; dr <= 1; dr++)
        for (int df = -1; df <= 1; df++) {
            if (!dr && !df) continue;
            int r = r0 + dr, f = f0 + df;
            for (int step = 1; r >= 0 && r < 9 && f >= 0 && f < 9; step++, r += dr, f += df) {
                int pc = b.bd[r * 9 + f];
                if (!pc) continue;
                if ((pc > 0) == (c == 0)) {
                    const Dir& x = D_[pc > 0 ? pc : -pc];
                    // その駒から sq への向きは (-dr,-df)。駒の向き表は先手基準
                    for (int j = 0; j < x.n; j++)
                        if (x.d[j][0] * sgn == -dr && x.d[j][1] * sgn == -df && (step == 1 || x.d[j][2]))
                            return true;
                }
                break;
            }
        }
    return false;
}

// 色 c の手(王手放置を気にしない)を順に fn へ渡す。fn が true を返したら打ち切る
template <class F>
inline bool each_move(const Board& b, int c, F fn) {
    const Dir* D_ = dirs();
    int sgn = c ? -1 : 1;
    auto rel = [c](int r) { return c ? 8 - r : r; };  // 0 が自分から見た一段目(敵陣の奥)
    // 玉の手を最後に回す必要はないが、盤の駒 → 打ち駒の順にする
    for (int i = 0; i < 81; i++) {
        int pc = b.bd[i];
        if (!pc || (pc > 0) != (c == 0)) continue;
        int t = pc > 0 ? pc : -pc;
        const Dir& x = D_[t];
        for (int j = 0; j < x.n; j++) {
            int r = i / 9, f = i % 9;
            for (;;) {
                r += x.d[j][0] * sgn; f += x.d[j][1] * sgn;
                if (r < 0 || r > 8 || f < 0 || f > 8) break;
                int to = r * 9 + f, dst = b.bd[to];
                if (dst && (dst > 0) == (c == 0)) break;
                bool can = t <= R && (rel(r) <= 2 || rel(i / 9) <= 2);
                if (can && fn(Mv{(signed char)i, (signed char)to, (signed char)t, 1})) return true;
                bool dead = ((t == P || t == L) && rel(r) == 0) || (t == N && rel(r) <= 1);
                if (!dead && fn(Mv{(signed char)i, (signed char)to, (signed char)t, 0})) return true;
                if (dst || !x.d[j][2]) break;
            }
        }
    }
    for (int t = P; t <= G; t++) {
        if (!b.hand[c][t]) continue;
        for (int to = 0; to < 81; to++) {
            if (b.bd[to]) continue;
            int rr = rel(to / 9);
            if (((t == P || t == L) && rr == 0) || (t == N && rr <= 1)) continue;
            if (t == P) {
                bool nifu = false;
                for (int r = 0; r < 9; r++) nifu |= b.bd[r * 9 + to % 9] == sgn * P;
                if (nifu) continue;
            }
            if (fn(Mv{-1, (signed char)to, (signed char)t, 0})) return true;
        }
    }
    return false;
}

inline Board make(const Board& b, int c, const Mv& m) {
    Board q = b;
    int sgn = c ? -1 : 1;
    if (m.from < 0) {
        q.hand[c][m.piece]--;
        q.bd[(int)m.to] = sgn * m.piece;
    } else {
        int cap = std::abs(q.bd[(int)m.to]);
        if (cap && cap != K) q.hand[c][cap >= PP ? (cap == H ? B : cap == D ? R : cap - 8) : cap]++;
        q.bd[(int)m.from] = 0;
        q.bd[(int)m.to] = sgn * (m.promo ? m.piece + 8 : m.piece);
    }
    return q;
}

// case1: 先手番。後手玉を取っても先手玉が安全な取り方があるか
inline bool sente_can_capture_safely(const Board& b) {
    int gk = find_king(b, 1);
    if (!attacked(b, gk, 0)) return false;
    return each_move(b, 0, [&](const Mv& m) {
        if (m.from < 0 || m.to != gk) return false;
        Board q = make(b, 0, m);
        return !attacked(q, find_king(q, 0), 1);
    });
}

// 後手の一手のあと、先手がどう指しても先手玉が取れる形が作れるか
inline bool gote_has_unstoppable(const Board& a) {
    int sk = find_king(a, 0);
    return each_move(a, 1, [&](const Mv& g) {
        if (g.from >= 0 && g.to == sk) return true;  // 後手が先手玉を直接取る(後手の勝ち)
        Board q = make(a, 1, g);
        bool escape = each_move(q, 0, [&](const Mv& s) {
            Board z = make(q, 0, s);
            return !attacked(z, find_king(z, 0), 1);
        });
        // 打ち歩詰めは反則: 打った歩自身が先手玉に王手をかけ(後手の歩は次の段の駒に利く)、逃れる手がない
        if (!escape && g.from < 0 && g.piece == P && g.to + 9 == find_king(q, 0)) return false;
        return !escape;
    });
}

// case2: 後手が詰んでいる局面。先手がどの取り方をしても後手が勝てるなら true
inline bool gote_bonus_wins(const Board& b) {
    int gk = find_king(b, 1);
    bool any = false;
    bool sente_has_way = each_move(b, 0, [&](const Mv& m) {
        if (m.from < 0 || m.to != gk) return false;
        any = true;
        return !gote_has_unstoppable(make(b, 0, m));  // この取り方なら先手の勝ち
    });
    return any && !sente_has_way;
}

#ifdef SHOGI_ENGINE_BUILD_TYPES
inline Board from_position(const YaneuraOu::Position& pos) {
    using namespace YaneuraOu;
    Board b;
    std::memset(&b, 0, sizeof b);
    for (Square sq = SQ_11; sq < SQ_NB; ++sq) {
        Piece pc = pos.piece_on(sq);
        if (pc == NO_PIECE) continue;
        b.bd[int(rank_of(sq)) * 9 + int(file_of(sq))] = (color_of(pc) == BLACK ? 1 : -1) * int(type_of(pc));
    }
    for (Color c : {BLACK, WHITE})
        for (PieceType pt : {PAWN, LANCE, KNIGHT, SILVER, BISHOP, ROOK, GOLD})
            b.hand[int(c)][int(pt)] = hand_count(pos.hand_of(c), pt);
    return b;
}
#endif

}  // namespace Bonus
#endif
