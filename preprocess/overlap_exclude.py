"""학습에서 뺄 목록 만들기: SArena 와 같은 그림인 SAgoge 생성 문항을 하나도 빠짐없이 적는다 (overlap_near report 다음에 실행).

  CUDA_VISIBLE_DEVICES= /DATA/jeongmin/envs/svgeval/bin/python -m preprocess.overlap_exclude {wide|list}

wide: overlap_near search 는 SArena 문항마다 20개까지만 봤으므로, 32×32 차이가 R 보다 작은 것을 개수 제한 없이 224 로 다시 비교한다 → near/wide.jsonl
list: 같은 그림의 SVG 글자가 들어 있는 SAgoge 생성 문항을 모두 찾는다 (편집 · 이해 데이터는 넣지 않음)
      → exclude/sagoge_overlap.jsonl (SAgoge 문항마다 한 줄) · exclude/sarena_overlap.jsonl (SArena 문항마다 한 줄)
"""
import collections, glob, json, os, sys
from multiprocessing import Pool

sys.argv[1:] or sys.exit(__doc__)
import numpy as np

from common.paths import DATA, SAGOGE
from preprocess.overlap_model import tables
from preprocess.overlap_near import N, OUT as NEAR, S, compare, load_lines, sarena, small
from preprocess.overlap_report import norm
from preprocess.sample_sagoge import RAW

OUT = f"{DATA}/overlap/exclude"; R = 12


def same(mean, ink): return ink <= .01 and mean <= 1          # overlap_near.same 과 같은 기준


def wide():
    import torch
    torch.set_num_threads(24); uniq = {}
    for _, _, svg, *_ in sarena(): uniq.setdefault(norm(svg), svg)
    q = {h: small(s) for h, s in uniq.items()}; keys = [h for h, x in q.items() if x is not None and x.std() >= 1]; Q = torch.tensor(np.stack([q[h] for h in keys]).reshape(len(keys), -1)).float() / 255
    q2 = (Q ** 2).sum(1); lim = (R / 255) ** 2 * S * S * 3; by = collections.defaultdict(list); ids = []; hs = []
    for p in sorted(glob.glob(f"{NEAR}/feat_*.npy")):
        F = np.load(p, mmap_mode="r"); base = len(ids)
        for l in open(p.replace("feat_", "meta_").replace(".npy", ".jsonl")): m = json.loads(l); ids.append(m["id"]); hs.append(m["h"])
        for s in range(0, len(F), 20000):
            X = torch.tensor(np.array(F[s:s + 20000]).reshape(-1, S * S * 3)).float() / 255; a, b = torch.where(q2[:, None] + (X ** 2).sum(1)[None] - 2 * Q @ X.T < lim)
            for u, v in zip(a.tolist(), b.tolist()): by[u].append(base + s + v)
    svgs = load_lines({ids[j] for v in by.values() for j in v}); h_of = dict(zip(ids, hs)); jobs = [(u, v[s:s + 400]) for u, v in by.items() for s in range(0, len(v), 400)]; print("다시 볼 쌍", sum(map(len, by.values())), flush=True)
    found = collections.defaultdict(set)
    with Pool(N) as pool:
        for (u, _), r in zip(jobs, pool.imap(compare, ((uniq[keys[u]], [(ids[j], svgs[ids[j]]) for j in v]) for u, v in jobs))):
            found[keys[u]] |= {h_of[i] for i, mean, _, ink in r if same(mean, ink)}
    with open(f"{NEAR}/wide.jsonl", "w") as f:
        for h, v in found.items():
            if v: f.write(json.dumps({"h": h, "same": sorted(v)}) + "\n")
    print("같은 그림이 있는 정답", sum(map(bool, found.values())), flush=True)


def scan(a):
    """생성 문항 [(줄 번호, 글자 해시, png md5)]"""
    k, want, png, pngs = a; out = []
    for i, l in enumerate(open(f"{SAGOGE}/{RAW[k]}", "rb")):
        r = json.loads(l); im = r.get("images") or []; h = norm(r["output"]); m = png.get(f"{k[2]}/{im[0]}") if im else None
        if h in want or m in pngs: out.append((i, h, m if m in pngs else None))
    return k, out


def make():
    near, by_item, blank, png = tables(); same_h = {h: {h, *v} for h, v in near.items()}; os.makedirs(OUT, exist_ok=True)          # 정답 해시 → 같은 그림의 해시들 (정답 글자 자신 포함)
    pngs = set(by_item.values()) - blank; items = [(t, i, norm(svg), by_item.get(f"icon/{i}" if t.startswith("icon") else f"{t}/{i}")) for t, i, svg, *_ in sarena()]; h2q, p2q, p2h = (collections.defaultdict(set) for _ in range(3))
    for t, i, h, m in items:
        for g in same_h[h]: h2q[g].add((t, i))
        if m in pngs: p2q[m].add((t, i))
    ans = collections.defaultdict(set)
    for t, i, h, _ in items: ans[h].add((t, i))
    with Pool(16) as pool:
        for _, o in pool.imap_unordered(scan, [(k, set(), png, pngs) for k in RAW]):          # PNG 파일이 같은 문항의 SVG 는 text2svg 데이터에도 있으므로 글자 목록에 더한다
            for _, h, m in o: p2h[h].add(m)
        same_file = collections.defaultdict(set, {h: set(v) for h, v in ans.items()})
        for h, ms in p2h.items():
            for m in ms: h2q[h] |= p2q[m]; same_file[h] |= p2q[m]
        want = set(h2q); rows = []; print("찾을 SVG 글자", len(want), flush=True)
        for k, o in pool.imap_unordered(scan, [(k, want, png, pngs) for k in RAW]):
            for i, h, m in o: rows.append({"id": f"{k[0]}/{k[1]}_{k[2]}_{i}", "file": RAW[k], "line": i, "q": h2q[h] | (p2q[m] if m else set()), "fq": same_file.get(h, set()) | (p2q[m] if m else set())})
    rows.sort(key=lambda x: (x["file"], x["line"])); by_q, kq = collections.Counter(), collections.Counter()          # SArena 문항마다 겹친 SAgoge 수 · 그중 파일이나 글자가 같은 수
    with open(f"{OUT}/sagoge_overlap.jsonl", "w") as f:
        for x in rows:
            q, fq = x.pop("q"), x.pop("fq"); x["sarena"] = {f"{t}/{i}": "file" if (t, i) in fq else "draw" for t, i in sorted(q, key=lambda a: (a[0], int(a[1])))}; f.write(json.dumps(x, ensure_ascii=False) + "\n")
            by_q.update(q); kq.update(a for a in q if a in fq)
    n = collections.Counter()
    with open(f"{OUT}/sarena_overlap.jsonl", "w") as f:
        for t, i, *_ in items:
            if by_q[t, i]: f.write(json.dumps({"id": i, "task": t, "match": "file" if kq[t, i] else "draw", "n_sagoge": by_q[t, i]}) + "\n"); n[t] += 1
    print(collections.Counter(x["id"].split("_")[0] for x in rows), len(rows)); print(dict(n))


if __name__ == "__main__": {"wide": wide, "list": make}[sys.argv[1]]()
