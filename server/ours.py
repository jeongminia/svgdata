"""ours300K (우리 학습 데이터 300K) 읽기 (preprocess/ours_index.py 가 만든 data/ours300k/). 답 · 원본 SVG 는 위치로 바로 읽는다."""
import collections, json, os

from common.paths import DATA, OURS, SAGOGE

_cache = {}
SORT = {"tok": "tok", "paths": "paths", "parts": "parts", "ssim": "ssim"}


def index():
    """(도메인 → 문항 목록, meta). meta.json 이 바뀌면 다시 읽는다."""
    mp = f"{DATA}/ours300k/meta.json"
    if not os.path.exists(mp): return {}, {}
    m = os.stat(mp).st_mtime
    if _cache.get("m") != m:
        rows = {}
        for dom in ("icon", "illustration"):
            with open(f"{DATA}/ours300k/index_{dom}.jsonl") as f: rows[dom] = [json.loads(l) for l in f]
        _cache.update(m=m, rows=rows, meta=json.load(open(mp)))
    return _cache["rows"], _cache["meta"]


def stale(meta):
    """색인을 만든 뒤 학습 파일이 바뀌었으면 그 파일 이름들 (위치가 맞지 않으므로 색인을 다시 만들어야 함)"""
    out = []
    for p, (size, mt) in meta.get("files", {}).items():
        s = os.stat(p) if os.path.exists(p) else None
        if s is None or s.st_size != size or abs(s.st_mtime - mt) > 1: out.append(p.replace(OURS + "/", ""))
    return out


def _read(path, off):
    with open(path, "rb") as f: f.seek(off); return f.readline()


def answer(x, dom):
    r = json.loads(_read(f"{OURS}/{dom}/{x['split']}.jsonl", x["off"]))
    return r["messages"][1]["content"] if r["id"] == x["id"] else None


def raw_svg(x):
    return json.loads(_read(f"{SAGOGE}/{x['raw']}", x["raw_off"]))["output"] if x["raw_off"] is not None else None


def search(q):
    """조건에 맞는 문항 (정렬까지) 과 구간 · 과제 · 나눔별 개수, meta"""
    rows, meta = index(); dom = q.get("bench", "illustration")
    if dom not in rows: return [], {}, meta
    task, split, b, ql = q.get("task", ""), q.get("split", ""), q.get("bin", ""), q.get("q", "").strip().lower()
    items = [x for x in rows[dom] if (not task or x["task"] == task) and (not split or x["split"] == split)
             and (q.get("replaced") != "1" or x["replaced"]) and (not ql or ql in x["id"].lower() or ql in x["ins"].lower())]
    n = collections.defaultdict(collections.Counter)            # 구간 조건을 넣기 전 개수 (표에 씀)
    for x in items: n[x["task"]][x["bin"]] += 1
    if b != "": items = [x for x in items if x["bin"] == int(b)]
    k = SORT.get(q.get("sort", ""))
    if k: items = sorted(items, key=lambda x: x[k], reverse=q.get("dir") == "desc")
    return items, n, meta
