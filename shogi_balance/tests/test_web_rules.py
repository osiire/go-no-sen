"""体験アプリ(play/web/index.html)の後の先の判定(JavaScript)が、固定データ fixtures.jsonl の期待値と一致するかを、
ヘッドレスの Chrome で調べる。Chrome(google-chrome / chromium)が無いときは飛ばす。

    python3 -m unittest tests.test_web_rules -v        (shogi_balance/ で実行)
"""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE.parent / "play/web/index.html"
CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
HAND = [("l7k/8G/8P/9/9/9/9/2G6/1KG6 w g 1", True), ("8k/8G/8P/9/9/9/9/2G6/1KG6 w g 1", False),
        ("8k/8G/8P/9/9/9/1g7/1S7/KL7 w p 1", False)]


@unittest.skipUnless(CHROME, "Chrome が無い")
class WebRulesTest(unittest.TestCase):
    def test_gote_winning_moves_match_fixtures(self):
        fx = [json.loads(l) for l in (HERE / "fixtures.jsonl").read_text().splitlines()]
        data = [[f["sfen"], f["gote_wins"], f["kind"]] for f in fx] + [[s, w, "hand"] for s, w in HAND]
        body = re.findall(r"<script>(.*?)</script>", WEB.read_text(), re.S)[-1]
        rules = body[:body.index("// ---------- 状態 ----------")]  # 盤・駒の動き・後の先の判定(画面の部分は含めない)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "rules.js").write_text(rules)
            (d / "t.html").write_text(
                '<!doctype html><meta charset=utf-8><pre id=o></pre><script src="rules.js"></script><script>'
                f"const D={json.dumps(data)}; let bad=[];"
                "for (const [s,w,k] of D){ const got=goteWinningFirstMoves(parseSfen(s)).length>0; if(got!==w) bad.push([k,s,got]); }"
                "document.getElementById('o').textContent='JSRESULT '+JSON.stringify({total:D.length,bad:bad});</script>")
            out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
                                  "--virtual-time-budget=20000", "--dump-dom", f"file://{d}/t.html"],
                                 capture_output=True, text=True, timeout=120).stdout
        m = re.search(r'<pre id="o">JSRESULT (\{.*?\})</pre>', out)
        self.assertTrue(m, "判定の結果が取れなかった")
        r = json.loads(m.group(1).replace("&quot;", '"'))
        self.assertEqual(r["bad"], [])
        self.assertEqual(r["total"], len(data))

    def test_puzzles_are_consistent(self):
        """体験アプリの出題すべてについて、木のどの手順をたどっても、手が合法で、最後に後手が詰まされ、
        後の先が成立する(後手に先手玉を詰ませる手がある)ことを確かめる。"""
        body = re.findall(r"<script>(.*?)</script>", WEB.read_text(), re.S)[-1]
        rules = body[:body.index("// ---------- 状態 ----------")]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "rules.js").write_text(rules)
            (d / "puzzles.js").write_text((WEB.parent / "puzzles.js").read_text())
            (d / "t.html").write_text(
                '<!doctype html><meta charset=utf-8><pre id=o></pre><script src="rules.js"></script><script src="puzzles.js"></script><script>'
                "let n=0, paths=0, bad=[];"
                "function walk(pos, color, node, trail){"
                "  if (node === 1) { paths++; if (color !== GOTE || !inCheck(pos, GOTE) || hasLegalMove(pos, GOTE)) bad.push(['not mated', trail]);"
                "    else if (!goteWinningFirstMoves(pos).length) bad.push(['no bonus', trail]); return; }"
                "  for (const u of Object.keys(node)) { const m = parseUsi(u);"
                "    if (!legalMoves(pos, color).some(x => sameMove(x, m))) { bad.push(['illegal', trail.concat(u)]); continue; }"
                "    walk(applyMove(pos, color, m), color ^ 1, node[u], trail.concat(u)); } }"
                "for (const p of PUZZLES) { n++; const pos = parseSfen(p.sfen); walk(pos, pos.turn, p.tree, []); }"
                "document.getElementById('o').textContent='JSRESULT '+JSON.stringify({n, paths, bad: bad.slice(0, 3), nbad: bad.length});</script>")
            out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
                                  "--virtual-time-budget=60000", "--dump-dom", f"file://{d}/t.html"],
                                 capture_output=True, text=True, timeout=180).stdout
        m = re.search(r'<pre id="o">JSRESULT (\{.*?\})</pre>', out)
        self.assertTrue(m, "結果が取れなかった")
        r = json.loads(m.group(1).replace("&quot;", '"'))
        self.assertGreater(r["n"], 100)
        self.assertEqual(r["nbad"], 0, r["bad"])


if __name__ == "__main__":
    unittest.main()
