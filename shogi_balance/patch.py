"""やねうら王のソースの写しに、後手の特典ルールを差し込む。使い方: patch.py <source dir>"""
import sys
from pathlib import Path

src = Path(sys.argv[1])


def edit(name, old, new, count=1, after=None):
    path = src / name
    text = path.read_text(encoding="utf-8-sig")
    start = text.index(after) if after else 0
    head, tail = text[:start], text[start:]
    found = tail.count(old)
    assert found == count or (count == 0 and found), (name, old, found)
    path.write_text(head + tail.replace(old, new, count or -1), encoding="utf-8")


def include(name, anchor, rel, types=False):
    define = "#define SHOGI_ENGINE_BUILD_TYPES\n" if types else ""
    edit(name, anchor, anchor + f'{define}#include "{rel}"\n')


# --- 合法手 (case1: 王手放置を許す。玉を取る手は指させず、探索の入口で決着させる) ---
include("position.cpp", '#include "extra/tools.h"\n', "bonus.h")
edit("position.cpp", "if (checkers())\n\t\t{\n\t\t\t// 王手されている局面なので合駒",
     "if (checkers() && Bonus::RULE != 1)\n\t\t{\n\t\t\t// 王手されている局面なので合駒")
edit("position.cpp", "// 王手している駒があるのか\n\t\tif (checkers())",
     "// 王手している駒があるのか\n\t\tif (checkers() && Bonus::RULE != 1)")
edit("position.cpp", "|| ((pawnEffect(us, to) == square_bb(square<KING>(~us)) && !legal_drop(to))));",
     "|| (Bonus::RULE != 1 && (pawnEffect(us, to) == square_bb(square<KING>(~us)) && !legal_drop(to))));")
edit("position.cpp", "bool Position::legal(Move m) const\n{\n", """bool Position::legal(Move m) const
{
	if (Bonus::RULE == 1)
		return m.is_drop() || type_of(piece_on(m.to_sq())) != KING;
""")

include("movegen.cpp", '#include "position.h"\n', "bonus.h")
edit("movegen.cpp", "if (pe & target2)\n", "if (Bonus::RULE != 1 && (pe & target2))\n", count=0)
edit("movegen.cpp", "auto last = pos.checkers() ? generateEvasionMoves<All>",
     "auto last = pos.checkers() && Bonus::RULE != 1 ? generateEvasionMoves<All>")
edit("movegen.cpp", """	if (Type == EVASIONS || Type == EVASIONS_ALL)
		return generateEvasionMoves<All>(pos, moveList);""", """	if (Type == EVASIONS || Type == EVASIONS_ALL)
		return Bonus::RULE == 1 ? generate<NON_EVASIONS, All>(pos, moveList)
		                        : generateEvasionMoves<All>(pos, moveList);""")

# --- 探索 ---
S = "engine/yaneuraou-engine/yaneuraou-search.cpp"
include(S, '#include "../../types.h"\n', "../../bonus.h", types=True)
edit(S, "namespace {\n\nconstexpr u64 NODES_LIMIT_OUTPUT", """namespace {

// case1: 手番側が相手の玉を取って勝てるか(後手は無条件、先手は自玉が安全な取り方だけ)
inline bool bonus_terminal_win(const Position& pos) {
    if (Bonus::RULE != 1)
        return false;
    const Color us = pos.side_to_move();
    if (!pos.effected_to(us, pos.square<KING>(~us)))
        return false;
    return us == WHITE || Bonus::sente_can_capture_safely(Bonus::from_position(pos));
}

// case2: 詰んでいる後手が、最後の特典で勝てるか
inline bool bonus_mated_gote_wins(const Position& pos) {
    return Bonus::RULE == 2 && pos.side_to_move() == WHITE && pos.checkers()
        && Bonus::gote_bonus_wins(Bonus::from_position(pos));
}

// case2: 先手の1手詰めの手 m を指すと、後手の特典が成立するか(成立するなら近道には使えない)
inline bool bonus_blocks_mate1(const Position& pos, Move m) {
    if (Bonus::RULE != 2 || pos.side_to_move() != BLACK)
        return false;
    auto idx = [](Square sq) { return int(rank_of(sq)) * 9 + int(file_of(sq)); };
    Bonus::Mv mv;
    if (m.is_drop())
        mv = {-1, (signed char)idx(m.to_sq()), (signed char)m.move_dropped_piece(), 0};
    else
        mv = {(signed char)idx(m.from_sq()), (signed char)idx(m.to_sq()),
              (signed char)type_of(pos.piece_on(m.from_sq())), (signed char)m.is_promote()};
    return Bonus::gote_bonus_wins(Bonus::make(Bonus::from_position(pos), 0, mv));
}
}  // namespace
""" + "\nnamespace {\n\nconstexpr u64 NODES_LIMIT_OUTPUT")

# root
edit(S, """    if (rootMoves.empty())
    {
        // rootで指し手がない""", """#if !STOCKFISH
    if (bonus_terminal_win(rootPos) || (rootMoves.empty() && bonus_mated_gote_wins(rootPos)))
    {
        probeResult.bestmove  = Move::win();
        probeResult.bestscore = mate_in(1);
        if (rootMoves.empty())
            rootMoves.emplace_back(Move::none());
        goto SKIP_SEARCH;
    }
#endif

    if (rootMoves.empty())
    {
        // rootで指し手がない""")

# 探索の入口
edit(S, "        // Step 3. Mate distance pruning. Even", """        if (bonus_terminal_win(pos))
            return mate_in(ss->ply + 1);

        // Step 3. Mate distance pruning. Even""")
edit(S, "    ASSERT_LV3(0 <= ss->ply && ss->ply < MAX_PLY);\n\n", """    ASSERT_LV3(0 <= ss->ply && ss->ply < MAX_PLY);

    if (bonus_terminal_win(pos))
        return mate_in(ss->ply + 1);

""", after="本探索と同様、最後の許容手での詰みを")

# 1手詰めの近道: 案1では使わない。案2では、後手の特典が成立する詰みだけ使わない
edit(S, "move = Mate::mate_1ply(pos);",
     "move = Bonus::RULE == 1 ? Move::none() : Mate::mate_1ply(pos);\n"
     "                if (move != Move::none() && bonus_blocks_mate1(pos, move))\n"
     "                    move = Move::none();", count=2)

# 詰み
edit(S, "        bestValue = excludedMove ? alpha : mated_in(ss->ply);\n#endif",
     "        bestValue = excludedMove ? alpha\n"
     "                  : bonus_mated_gote_wins(pos) ? mate_in(ss->ply + 3) : mated_in(ss->ply);\n#endif")
edit(S, "		return mated_in(ss->ply);  // Plies to mate from the root\n                                   // rootから詰みまでの手数。",
     "		return bonus_mated_gote_wins(pos) ? mate_in(ss->ply + 3) : mated_in(ss->ply);")
