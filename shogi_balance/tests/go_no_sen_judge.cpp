// bonus.h の審判(後の先)を標準入力の SFEN ごとに呼び、後手が勝てれば 1、勝てなければ 0 を出す。
// 使い方: BONUS_RULE=go-no-sen ./judge < sfen一覧   (bonus.h は shogi_balance/bonus.h)
#include <cstdio>
#include <cstring>
#include <iostream>
#include <sstream>
#include <string>
#include "bonus.h"
using namespace Bonus;

static Board parse(const std::string& sfen) {
    Board b;
    std::memset(&b, 0, sizeof b);
    std::istringstream is(sfen);
    std::string pos, turn, hands;
    is >> pos >> turn >> hands;
    const char* names = " PLNSBRGK";
    int r = 0, c = 0;
    bool promo = false;
    for (char ch : pos) {
        if (ch == '/') { r++; c = 0; }
        else if (ch == '+') promo = true;
        else if (isdigit(ch)) c += ch - '0';
        else {
            int t = std::strchr(names, toupper(ch)) - names + (promo ? 8 : 0);
            b.bd[r * 9 + (8 - c)] = isupper(ch) ? t : -t;  // SFEN は9筋から。盤の f は筋番号-1
            c++;
            promo = false;
        }
    }
    int n = 0;
    for (char ch : hands) {
        if (ch == '-') break;
        if (isdigit(ch)) n = n * 10 + ch - '0';
        else { b.hand[isupper(ch) ? 0 : 1][std::strchr(names, toupper(ch)) - names] = n ? n : 1; n = 0; }
    }
    return b;
}

int main() {
    if (RULE != 1) { std::fprintf(stderr, "BONUS_RULE=go-no-sen を指定すること\n"); return 2; }
    std::string line;
    while (std::getline(std::cin, line)) { std::printf("%d\n", (int)gote_bonus_wins(parse(line))); std::fflush(stdout); }
}
