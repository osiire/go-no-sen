"""棋譜ビューア用のKIFの検査。cshogi(別実装のKIF読み込み)で読み直して、元の手と一致することを確かめる。
  cd shogi_balance && python3 -m unittest tests.test_kifu
"""
import json
import unittest
import zipfile
from pathlib import Path

PLAY = Path(__file__).resolve().parent.parent / "play"


class KifuTest(unittest.TestCase):
    def setUp(self):
        self.games = json.load(open(PLAY / "data/kifu_pick.json"))

    def test_counts(self):
        self.assertEqual(sum(1 for g in self.games if g["winner"] == 0), 20)
        self.assertEqual(sum(1 for g in self.games if g["winner"] == 1), 20)

    def test_kif_roundtrip(self):
        import cshogi
        from cshogi import KIF
        for g in self.games:
            f = next((PLAY / "web/kifu").glob(f"*-g{g['game']}.kifu"))
            p = KIF.Parser.parse_file(str(f))
            self.assertEqual([cshogi.move_to_usi(m) for m in p.moves], g["moves"].split(), f.name)
            self.assertEqual(p.endgame, "%TORYO")

    def test_eval_comments(self):
        for g in self.games:
            f = next((PLAY / "web/kifu").glob(f"*-g{g['game']}.kifu"))
            n = sum(1 for line in f.read_text(encoding="utf-8").splitlines() if line.startswith("*#評価値="))
            self.assertEqual(n, len(g["scores"].split()), f.name)  # 序盤8手を除く全手と、投了

    def test_zip(self):
        with zipfile.ZipFile(PLAY / "web/kifu/go-no-sen-nagisa-kifu.zip") as z:
            names = z.namelist()
        self.assertEqual(sum(n.endswith(".kifu") for n in names), 40)
        self.assertIn("README.txt", names)


if __name__ == "__main__":
    unittest.main()
