"""先手が後手を詰ました対局の、終局の SFEN を出力する。使い方: mated.py <results.jsonl>"""
import json, sys, cshogi
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r["winner"] == 0 and r["reason"] == "mate":
        b = cshogi.Board()
        for u in r["moves"].split():
            b.push_usi(u)
        print(b.sfen())
