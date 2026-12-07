"""데이터 · 벤치마크 보기 대시보드 서버 (표준 라이브러리만 씀).

  python3 server.py --port 8790
  노트북에서: ssh -L 8790:localhost:8790 <서버>  →  http://localhost:8790

제공하는 것
  /                          web/index.html
  /api/sagoge?bench&task&stage&page&n&q&used   SAgoge 표본 (build_sagoge.py 가 만든 data/*.jsonl)
  /api/sarena?bench&task&page&n&q&runs&ids     SArena 문항 (정답 그림 · 지시문 · 캡션) + 고른 모델들의 출력
  /api/runs?bench&task                        그 과제에 출력 그림이 있는 모델 목록과 점수
  /api/answer?bench&task&run&id               모델 출력 원문 (plan + svg) 과 토큰 수
  /file/<절대 경로>                             /DATA 아래 허용된 폴더의 그림 · svg 파일
"""
import argparse, functools, json, os, re, sys, threading, urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__)); WEB = f"{HERE}/web"; DATA = f"{HERE}/data"
SARENA = "/DATA/jeongmin/svg/data/SArena_v2/zip"          # 저자 수정판 (11/07). 일러스트 text2svg 정답은 text2svg_references/
MEDIA = "/DATA/jeongmin/svg/data/SAgoge/media/media"
EVAL = "/DATA/jeongmin/svg/eval_runs"
ALLOW = ["/DATA/jeongmin/svg/data/SArena_v2", "/DATA/jeongmin/svg/data/SAgoge/media", EVAL, "/DATA/jeongmin/svg/outputs"]
BENCH_DIR = {"icon": f"{SARENA}/Icon/generation", "illustration": f"{SARENA}/illustration"}
_lock = threading.Lock()


def jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f]


def instruction_of(text):
    m = re.search(r"Instruction:\s*(.*)", text.replace("<image>", ""), re.S)
    return (m.group(1) if m else text).strip()


@functools.lru_cache(None)
def sagoge(bench, task, stage):
    p = f"{DATA}/sagoge_{bench}_{task}_{stage}.jsonl"
    if not os.path.exists(p): return [], {}
    meta = {}; mp = p.replace(".jsonl", ".meta.json")
    if os.path.exists(mp): meta = json.load(open(mp))
    return jsonl(p), meta


@functools.lru_cache(None)
def sarena(bench, task):
    """SArena 문항: id, 지시문, 정답 그림 · svg 경로, 캡션."""
    d = BENCH_DIR[bench]
    if bench == "illustration" and task == "text2svg": gt = f"{d}/text2svg_references"      # 384개가 img2svg 그림과 다름 → 수정판 기준 그림
    else: gt = d
    cap = {}
    cp = f"{gt}/caption.jsonl"
    if os.path.exists(cp):
        for r in jsonl(cp): cap[os.path.splitext(r["image"])[0]] = " ".join(c.get("generated_text", "").strip() for c in r.get("caption", []))
    items = []
    for r in jsonl(f"{d}/{task}.jsonl"):
        i = str(r["id"])
        items.append({"id": i, "instruction": instruction_of(r["conversations"][0]["value"]), "gt_svg_text": r["conversations"][1]["value"],
                      "gt_image": f"{gt}/images/{i}.png", "gt_svg": f"{gt}/svg/{i}.svg", "caption": cap.get(i, "")})
    return items


@functools.lru_cache(None)
def runs(bench, task):
    """eval_runs/<run>/<bench>/result.json 을 읽어, 이 과제의 출력 폴더와 점수를 모은다."""
    out = []
    for run in sorted(os.listdir(EVAL)):
        rp = f"{EVAL}/{run}/{bench}/result.json"; mp = f"{EVAL}/{run}/{bench}/meta.json"
        res = json.load(open(rp)) if os.path.exists(rp) else {}
        meta = json.load(open(mp)) if os.path.exists(mp) else {}
        d = (res.get("dirs") or {}).get(task) or f"{EVAL}/{run}/{bench}/{task}"
        has_img = os.path.isdir(f"{d}/images"); sc = res.get(task) or {}
        if isinstance(sc.get("official"), dict): sc = {**{k: v for k, v in sc.items() if not isinstance(v, dict)}, **sc["official"]}
        if not has_img and not sc: continue
        out.append({"run": run, "dir": d, "images": has_img, "n_images": len(os.listdir(f"{d}/images")) if has_img else 0,
                    "scores": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in sc.items()},
                    "note": res.get("note") or meta.get("note") or "", "decoding": res.get("decoding") or meta.get("decoding") or "",
                    "source": res.get("source", "ours"), "scored": res.get("scored", "")})
    return out


@functools.lru_cache(None)
def answers(run_dir):
    p = f"{run_dir}/output.jsonl"
    if not os.path.exists(p): return {}
    return {str(r["id"]): r for r in jsonl(p)}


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
            if u.path.startswith("/file/"): return self.serve_file("/" + urllib.parse.unquote(u.path[6:]).lstrip("/"))
            if u.path == "/api/sagoge": return self.api_sagoge(q)
            if u.path == "/api/sarena": return self.api_sarena(q)
            if u.path == "/api/runs": return self.send_json(runs(q.get("bench", "icon"), q.get("task", "text2svg")))
            if u.path == "/api/answer": return self.api_answer(q)
            if u.path == "/api/summary": return self.api_summary()
            self.send_json({"error": "없는 경로"}, 404)
        except Exception as e:
            self.send_json({"error": f"{type(e).__name__}: {e}"}, 500)

    def serve_file(self, path):
        path = os.path.abspath(path)
        if not (path.startswith(WEB + "/") or any(path.startswith(a + "/") for a in ALLOW)) or not os.path.isfile(path):
            return self.send_json({"error": "열 수 없는 파일"}, 404)
        ext = os.path.splitext(path)[1].lower()
        ct = {".png": "image/png", ".svg": "image/svg+xml", ".html": "text/html; charset=utf-8", ".webp": "image/webp", ".jpg": "image/jpeg", ".json": "application/json"}.get(ext, "application/octet-stream")
        with open(path, "rb") as f: b = f.read()
        self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store" if ext == ".html" else "max-age=3600"); self.end_headers(); self.wfile.write(b)

    def api_sagoge(self, q):
        bench, task, stage = q.get("bench", "icon"), q.get("task", "text2svg"), q.get("stage", "stage1")
        items, meta = sagoge(bench, task, stage)
        if q.get("used") == "1": items = [x for x in items if x["used"]]
        elif q.get("used") == "0": items = [x for x in items if not x["used"]]
        r = page(items, q.get("q", ""), int(q.get("page", 1)), int(q.get("n", 60)))
        r["items"] = [{**x, "image": f"{MEDIA}/{x['image']}" if x.get("image") else None} for x in r["items"]]
        r["meta"] = meta; self.send_json(r)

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
    print(f"http://{a.host}:{a.port}  (노트북: ssh -L {a.port}:localhost:{a.port} 서버)", file=sys.stderr)
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()
