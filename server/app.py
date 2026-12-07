"""데이터 · 벤치마크 보기 대시보드 서버 (표준 라이브러리만 씀).

  python3 -m server.app --port 8790
  노트북에서: ssh -L 8790:localhost:8790 <서버>  →  http://localhost:8790

제공하는 것
  /                          web/index.html (/css · /js 도 web 아래에서)
  /api/sagoge?bench&task&stage&page&n&q&used   SAgoge 표본 (preprocess/sample_sagoge.py 가 만든 data/*.jsonl)
  /api/sarena?bench&task&page&n&q&runs&ids     SArena 문항 (정답 그림 · 지시문 · 캡션) + 고른 모델들의 출력
  /api/runs?bench&task                        그 과제에 출력 그림이 있는 모델 목록과 점수
  /api/answer?bench&task&run&id               모델 출력 원문 (plan + svg) 과 토큰 수
  /api/groups · /api/pool?gid&show&min_el&max_el&…   고르기 탭의 그룹과 문항
  /api/overlap?bench&kind&task&trained&q&page&n   SAgoge 와 SArena 에 같이 들어 있는 그림과 분류별 개수
  POST /api/pick · /api/groups/{create,rename,delete,save}   담기 · 빼기 · 그룹 관리 · jsonl 저장
  /file/<절대 경로>                             /DATA 아래 허용된 폴더의 그림 · svg 파일
"""
import argparse, json, os, sys, urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from common.paths import ALLOW, MEDIA, WEB
from server import overlap, select
from server.runs import answers, runs
from server.sagoge import by_id, sagoge
from server.sarena import sarena


def page(items, q, p, n):
    if q:
        ql = q.lower()
        items = [x for x in items if ql in (x.get("instruction", "") + " " + x.get("caption", "") + " " + x["id"]).lower()]
    total = len(items); s = (p - 1) * n
    return {"total": total, "page": p, "n": n, "items": items[s:s + n]}


class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def send_json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        try:
            if u.path == "/" or u.path == "/index.html": return self.serve_file(f"{WEB}/index.html")
            if u.path.startswith(("/css/", "/js/")): return self.serve_file(WEB + u.path)
            if u.path.startswith("/file/"): return self.serve_file("/" + urllib.parse.unquote(u.path[6:]).lstrip("/"))
            if u.path == "/api/sagoge": return self.api_sagoge(q)
            if u.path == "/api/sarena": return self.api_sarena(q)
            if u.path == "/api/runs": return self.send_json(runs(q.get("bench", "icon"), q.get("task", "text2svg")))
            if u.path == "/api/answer": return self.api_answer(q)
            if u.path == "/api/groups": return self.send_json(select.groups())
            if u.path == "/api/pool": return self.api_pool(q)
            if u.path == "/api/overlap": return self.api_overlap(q)
            if u.path == "/api/summary": return self.api_summary()
            self.send_json({"error": "없는 경로"}, 404)
        except Exception as e:
            self.send_json({"error": f"{type(e).__name__}: {e}"}, 500)

    def do_POST(self):
        try:
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json": return self.send_json({"error": "json 만 받습니다"}, 415)          # 다른 사이트가 보내는 폼 요청 막기
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))); p = self.path
            if p == "/api/pick": return self.send_json(select.pick(int(b["gid"]), list(b["ids"]), bool(b["on"])))
            if p == "/api/groups/create": return self.send_json(select.create(b.get("name")))
            if p == "/api/groups/rename": return self.send_json(select.rename(int(b["gid"]), b.get("name")))
            if p == "/api/groups/delete": return self.send_json(select.delete(int(b["gid"])))
            if p == "/api/groups/save": return self.send_json(select.save(int(b["gid"])))
            self.send_json({"error": "없는 경로"}, 404)
        except ValueError as e: self.send_json({"error": str(e)}, 400)
        except Exception as e: self.send_json({"error": f"{type(e).__name__}: {e}"}, 500)

    def serve_file(self, path):
        path = os.path.abspath(path)
        if not (path.startswith(WEB + "/") or any(path.startswith(a + "/") for a in ALLOW)) or not os.path.isfile(path):
            return self.send_json({"error": "열 수 없는 파일"}, 404)
        ext = os.path.splitext(path)[1].lower()
        ct = {".png": "image/png", ".svg": "image/svg+xml", ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".webp": "image/webp", ".jpg": "image/jpeg", ".json": "application/json"}.get(ext, "application/octet-stream")
        with open(path, "rb") as f: b = f.read()
        self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store" if ext in (".html", ".css", ".js") else "max-age=3600"); self.end_headers(); self.wfile.write(b)

    def api_sagoge(self, q):
        bench, task, stage = q.get("bench", "icon"), q.get("task", "text2svg"), q.get("stage", "stage1")
        items, meta = sagoge(bench, task, stage)
        if q.get("used") == "1": items = [x for x in items if x["used"] is True]
        elif q.get("used") == "0": items = [x for x in items if x["used"] is False]
        r = page(items, q.get("q", ""), int(q.get("page", 1)), int(q.get("n", 60)))
        r["items"] = [{**x, "image": f"{MEDIA}/{x['image']}" if x.get("image") else None} for x in r["items"]]
        r["meta"] = meta; self.send_json(r)

    def api_pool(self, q):
        gid = int(q.get("gid") or 0); ids = select.picked_ids(gid); show = q.get("show", "")
        items = select.picked(gid) if show == "picked" else sagoge(q.get("bench", "icon"), q.get("task", "text2svg"), q.get("stage", "stage1"))[0]
        if show == "unpicked": items = [x for x in items if x["id"] not in ids]
        if q.get("used") in ("0", "1"): items = [x for x in items if x["used"] is (q["used"] == "1")]
        lo, hi = int(q.get("min_el") or 0), int(q.get("max_el") or 10**9); items = [x for x in items if lo <= x["n_el"] <= hi]
        r = page(items, q.get("q", ""), max(1, int(q.get("page", 1))), max(1, int(q.get("n") or 60)))
        r["picked"] = [x["id"] for x in r["items"] if x["id"] in ids]; self.send_json(r)

    def api_overlap(self, q):
        items, n = overlap.search(q); self.send_json({**page(items, "", max(1, int(q.get("page", 1))), min(500, max(1, int(q.get("n") or 60)))), "counts": n})

    def api_sarena(self, q):
        bench, task = q.get("bench", "icon"), q.get("task", "text2svg"); items = sarena(bench, task)
        if q.get("ids"): want = set(q["ids"].split(",")); items = [x for x in items if x["id"] in want]
        sel = [r for r in q.get("runs", "").split(",") if r]; rd = {r["run"]: r for r in runs(bench, task)}
        only_fail = q.get("fail") == "1"
        if only_fail and sel:
            def failed(x): return any(not os.path.exists(f"{rd[r]['dir']}/images/{x['id']}.png") for r in sel if r in rd)
            items = [x for x in items if failed(x)]
        r = page([{k: v for k, v in x.items() if k != "gt_svg_text"} for x in items], q.get("q", ""), int(q.get("page", 1)), int(q.get("n", 24)))
        for x in r["items"]:
            x["outputs"] = {}
            for run in sel:
                if run not in rd: continue
                d = rd[run]["dir"]; ip = f"{d}/images/{x['id']}.png"; a = answers(d).get(x["id"], {})
                x["outputs"][run] = {"image": ip if os.path.exists(ip) else None, "n_tokens": a.get("n_tokens"), "hit_budget": a.get("hit_budget")}
        self.send_json(r)

    def api_answer(self, q):
        bench, task, run, i = q["bench"], q["task"], q["run"], q["id"]
        if run == "GT":
            x = next((x for x in sarena(bench, task) if x["id"] == i), None)
            return self.send_json({"answer": x["gt_svg_text"] if x else "", "instruction": x["instruction"] if x else ""})
        rd = {r["run"]: r for r in runs(bench, task)}
        if run not in rd: return self.send_json({"error": "없는 run"}, 404)
        a = answers(rd[run]["dir"]).get(i, {}); self.send_json({k: a.get(k) for k in ("answer", "n_tokens", "hit_budget", "extracted")})

    def api_summary(self):
        s = {"sagoge": {}, "sarena": {}}
        for b in ("icon", "illustration"):
            for t in ("text2svg", "img2svg"):
                for st in ("stage1", "stage2"):
                    items, meta = sagoge(b, t, st)
                    if items: s["sagoge"][f"{b}/{t}/{st}"] = {"sampled": len(items), **meta}
                s["sarena"][f"{b}/{t}"] = {"n": len(sarena(b, t)), "runs": len([r for r in runs(b, t) if r["images"]])}
        self.send_json(s)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8790); ap.add_argument("--host", default="127.0.0.1"); a = ap.parse_args()
    print(f"표본 {len(by_id())}개 읽음", file=sys.stderr)          # 미리 읽어 두어 첫 화면이 기다리지 않게
    print(f"http://{a.host}:{a.port}  (노트북: ssh -L {a.port}:localhost:{a.port} 서버)", file=sys.stderr)
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()
