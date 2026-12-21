"""AI対局に使うエンジン(play/web/engine/yaneuraou.wasm、後の先のパッチ入り)が、詰まされた後手の局面で、
後手が勝てるなら bestmove win、勝てないなら resign を返すかを、ヘッドレスの Chrome で調べる。
固定データ fixtures.jsonl の一部(勝てる25、勝てない15、打ち歩詰め・玉の動きだけが絡む20)。Chrome が無いときは飛ばす。

    python3 -m unittest tests.test_wasm_engine -v        (shogi_balance/ で実行。十数秒)
"""
import functools
import http.server
import json
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE.parent / "play/web"
CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)

PAGE = """<!doctype html><meta charset=utf-8><pre id=o>running</pre><script src="engine/yaneuraou.js"></script><script>
const D=%s;
(async()=>{ try{
 const file=async n=>new Uint8Array(await (await fetch("engine/"+n)).arrayBuffer());
 const [nn,pr]=await Promise.all([file("nn.bin"),file("progress.bin")]);
 const e=await YaneuraOu_GoNoSen(); let waiter=null;
 e.addMessageListener(l=>{ if(waiter&&l.startsWith(waiter.k)){const w=waiter;waiter=null;w.r(l);} });
 const send=(c,k)=>{const p=k?new Promise(r=>waiter={k,r}):null; e.postMessage(c); return p;};
 e.FS.mkdir("/eval"); e.FS.writeFile("/eval/nn.bin",nn); e.FS.writeFile("/eval/progress.bin",pr);
 await send("usi","usiok");
 for(const o of ["EvalDir value /eval","FV_SCALE value 24","BookFile value no_book","Threads value 1","USI_Hash value 16"]) send("setoption name "+o);
 await send("isready","readyok");
 let bad=[];
 for(const [s,w,k] of D){ send("usinewgame"); await send("isready","readyok"); send("position sfen "+s);
   const b=(await send("go nodes 1000","bestmove")).split(" ")[1]; if(b!==(w?"win":"resign")) bad.push([k,b,s]); }
 await fetch("/result",{method:"POST",body:JSON.stringify({total:D.length,bad:bad})});
 }catch(err){ await fetch("/result",{method:"POST",body:JSON.stringify({error:String(err)})}); } })();
</script>"""


RESULTS = []


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # ページが結果を送ってくる(時計を進めるだけの --dump-dom では、エンジンの別スレッドの完了を待てない)
        RESULTS.append(self.rfile.read(int(self.headers["Content-Length"])).decode())
        self.send_response(204)
        self.end_headers()

    def end_headers(self):  # WASM のスレッドに必要なヘッダー(play/serve.py と同じ)
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        super().end_headers()

    def log_message(self, *a):
        pass


@unittest.skipUnless(CHROME and (WEB / "engine/yaneuraou.wasm").exists(), "Chrome かエンジンが無い")
class WasmEngineTest(unittest.TestCase):
    def test_bonus_verdict(self):
        fx = [json.loads(l) for l in (HERE / "fixtures.jsonl").read_text().splitlines()]
        pick = lambda kinds, n: [f for f in fx if f["kind"] in kinds][:n]
        sel = pick(("win",), 25) + pick(("lose",), 15) + pick(("pawn_drop_only", "king_move_only"), 20)
        data = [[f["sfen"], f["gote_wins"], f["kind"]] for f in sel]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "engine").symlink_to(WEB / "engine")
            (d / "t.html").write_text(PAGE % json.dumps(data))
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(d)))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            RESULTS.clear()
            proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={d}/profile",
                                     f"http://127.0.0.1:{srv.server_address[1]}/t.html"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for _ in range(240):
                    if RESULTS:
                        break
                    time.sleep(0.5)
            finally:
                proc.terminate()
                proc.wait()
                srv.shutdown()
        self.assertTrue(RESULTS, "結果が取れなかった(エンジンが動かない)")
        r = json.loads(RESULTS[0])
        self.assertNotIn("error", r)
        self.assertEqual(r["bad"], [])
        self.assertEqual(r["total"], len(data))


if __name__ == "__main__":
    unittest.main()
