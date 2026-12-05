// 詰みの局面(1行1局面の SFEN、後手番)で、案2の特典が成功する割合を数える
#include <cstdio>
#include <cstring>
#include <iostream>
#include <sstream>
#include <string>
#include "bonus.h"
using namespace Bonus;
static Board parse(const std::string& sfen) {
    Board b; std::memset(&b, 0, sizeof b);
    std::istringstream is(sfen);
    std::string pos, turn, hands;
    is >> pos >> turn >> hands;
    const char* names = " PLNSBRGK";
    int r = 0, c = 0; bool promo = false;
    for (char ch : pos) {
        if (ch == '/') { r++; c = 0; }
        else if (ch == '+') promo = true;
        else if (isdigit(ch)) c += ch - '0';
        else {
            int t = std::strchr(names, toupper(ch)) - names + (promo ? 8 : 0);
            // SFEN は9筋から。盤の f は筋番号-1
            b.bd[r * 9 + (8 - c)] = isupper(ch) ? t : -t;
            c++; promo = false;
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
    int n = 0, win = 0;
    std::string line;
    while (std::getline(std::cin, line)) { n++; win += gote_bonus_wins(parse(line)); }
    std::printf("mated positions %d, bonus succeeds %d (%.1f%%)\n", n, win, n ? 100.0 * win / n : 0);
}
