"""SArena 와 겹치는 SAgoge 문항 세기 2단계: PNG · SVG 대조 결과를 SArena 문항 단위로 모은다 (overlap 다음에 실행).

  python3 -m preprocess.overlap_report

PNG 같음 = 파일 md5 가 같음. SVG 같음 = 공백만 정리한 글자가 완전히 같음.
학습에 씀 = 겹친 SAgoge 문항의 SVG 가 이 서버의 train · val 목록에 있음 (mark_used 와 같은 기준, scaleup 제외).
출력: data/overlap/items.jsonl (겹친 SArena 문항마다 한 줄) · data/overlap/summary.json
"""
import collections, json, re
from multiprocessing import Pool

from common.paths import BENCH_DIR, DATA, SAGOGE
from preprocess.mark_used import md5, rows_of, train_files
from preprocess.sample_sagoge import RAW


def norm(svg): return md5(re.sub(r"\s+", " ", svg.strip()))


def scan(job):
    """원본 하나 → PNG 나 SVG 가 SArena 와 같은 줄 [(id, png md5, 정리한 svg md5, svg md5)]."""
    key, png, svgs = job; out = []
    with open(f"{SAGOGE}/{RAW[key]}", "rb") as f:
        for i, l in enumerate(f):
            r = json.loads(l); im = r.get("images") or []; p = png.get(f"{key[2]}/{im[0]}") if im else None; s = norm(r["output"])
            if p or s in svgs: out.append((f"{key[0]}/{key[1]}_{key[2]}_{i}", p, s if s in svgs else None, md5(r["output"])))
    return out


def used_md5(job):
    key, rows, want = job; out = set()
    with open(f"{SAGOGE}/{RAW[key]}", "rb") as f:
        for i, l in enumerate(f):
            if i in rows:
                h = md5(json.loads(l)["output"])
                if h in want: out.add(h)
    return out


def main():
    d = json.load(open(f"{DATA}/overlap/png.json")); by_item = {i: h for h, v in d["sarena"].items() for i in v}; items = {}
    for b in ("icon", "illustration"):
        for t in ("text2svg", "img2svg"):
            for l in open(f"{BENCH_DIR[b]}/{t}.jsonl"):
                r = json.loads(l); items[f"{b}/{t}", str(r["id"])] = (by_item.get(f"icon/{r['id']}" if b == "icon" else f"{b}/{t}/{r['id']}"), norm(r["conversations"][1]["value"]))
    svgs = {s for _, s in items.values()}; by_png, by_svg = collections.defaultdict(list), collections.defaultdict(list); rows = collections.defaultdict(set)
    with Pool(12) as pool:
        for out in pool.imap_unordered(scan, [(k, d["sagoge"], svgs) for k in RAW]):
            for i, p, s, h in out:
                if p: by_png[p].append((i, h))
                if s: by_svg[s].append((i, h))
        for _, s in pool.imap_unordered(rows_of, train_files()):
            for b, t, st, i in s: rows[b, t, st].add(i)
        want = {h for m in (by_png, by_svg) for v in m.values() for _, h in v}
        used = set().union(*pool.imap_unordered(used_md5, [(k, rows[k], want) for k in RAW]))
    for p in [p for p, v in by_png.items() if len(v) > 1000]: del by_png[p]          # 완전히 하얀 빈 그림 (SAgoge 18K개 · SArena 아이콘 3개) 은 겹침이 아님
    summ = {}
    with open(f"{DATA}/overlap/items.jsonl", "w") as f:
        for (task, i), (p, s) in items.items():
            c = summ.setdefault(task, collections.Counter()); c["전체"] += 1; a, b = by_png.get(p, []), by_svg.get(s, []); m = dict(a + b)
            if not m: continue
            u = any(h in used for h in m.values()); c["PNG 같음"] += bool(a); c["SVG 같음"] += bool(b); c["둘 다 같음"] += bool(a and b); c["하나라도 같음"] += 1; c["PNG 같음 · 학습에 씀"] += any(h in used for _, h in a); c["하나라도 같음 · 학습에 씀"] += u
            for src in {x.split("/")[0] for x, _ in a}: c[f"PNG 같음 · SAgoge {src}"] += 1
            f.write(json.dumps({"task": task, "id": i, "png": bool(a), "svg": bool(b), "used": u, "n_sagoge": len(m), "sagoge": sorted(m)[:20]}, ensure_ascii=False) + "\n")
    json.dump(summ, open(f"{DATA}/overlap/summary.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(summ, ensure_ascii=False, indent=1))


if __name__ == "__main__": main()
