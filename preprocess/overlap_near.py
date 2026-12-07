"""SArena 와 거의 같은 SAgoge 그림 찾기: 파일이나 글자가 달라도 그려 보면 같은 것까지 센다 (overlap_report 다음에 실행).

  CUDA_VISIBLE_DEVICES= /DATA/jeongmin/envs/svgeval/bin/python -m preprocess.overlap_near {render|search|text|report}

render: SAgoge 생성 문항의 서로 다른 SVG 를 모두 32×32 로 그린다 → near/feat_*.npy · near/meta_*.jsonl
search: SArena 문항마다 가장 가까운 20개를 찾고 224×224 로 다시 그려 차이를 잰다 → near/cand.jsonl
text:   편집 · 이해 과제의 SVG 글자와 지시문 글자를 SArena 와 대조한다 → near/text.json
report: 같은 그림 (그린 부분 중 다른 픽셀 1% 이하 · 평균 색 차이 1 이하) 을 세고 학습 목록별 개수와 그림을 만든다 → near/items.jsonl · near/summary.json · near/<종류>_<쪽>.png
"""
import collections, glob, io, itertools, json, os, re, sys
from multiprocessing import Pool

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(v, "1" if sys.argv[-1] != "search" else "32")
import cairosvg
import numpy as np
from PIL import Image

from common.paths import BENCH_DIR, DATA, SAGOGE
from preprocess.mark_used import md5, rows_of, train_files
from preprocess.overlap_report import norm
from preprocess.sample_sagoge import RAW

OUT = f"{DATA}/overlap/near"; S = 32; BIG = 224; N = 28; TOP = 20


def draw(svg, size): return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=size, output_height=size, background_color="white"))).convert("RGB")


def small(svg):
    try: return np.asarray(draw(svg, 2 * S).resize((S, S), Image.BOX), np.uint8)
    except Exception: return None


def work(a): return a[0], small(a[1])


def sarena():
    """[(과제, id, 정답 SVG, 평가 그림 경로, 지시문)]"""
    out = []
    for b in ("icon", "illustration"):
        for t in ("text2svg", "img2svg"):
            d = f"{BENCH_DIR[b]}/text2svg_references/images" if (b, t) == ("illustration", "text2svg") else f"{BENCH_DIR[b]}/images"
            for r in map(json.loads, open(f"{BENCH_DIR[b]}/{t}.jsonl")): out.append((f"{b}/{t}", str(r["id"]), r["conversations"][1]["value"], f"{d}/{r['id']}.png", r["conversations"][0]["value"]))
    return out


def render():
    os.makedirs(OUT, exist_ok=True); rows = collections.defaultdict(set); seen = {}
    with Pool(16) as p:
        for _, s in p.imap_unordered(rows_of, train_files()):
            for b, t, st, i in s: rows[b, t, st].add(i)
    for k, p in RAW.items():          # 1) 서로 다른 SVG 마다 처음 나온 줄 · 나온 횟수 · 학습 목록에 있는지
        for i, l in enumerate(open(f"{SAGOGE}/{p}", "rb")):
            h = norm(json.loads(l)["output"]); e = seen.setdefault(h, [k, i, 0, False]); e[2] += 1; e[3] |= i in rows[k]
        print(k, "줄", i + 1, "누적 서로 다른 SVG", len(seen), flush=True)
    for k, p in RAW.items():          # 2) 처음 나온 줄만 그린다
        name = "_".join(k); want = {e[1]: (h, e) for h, e in seen.items() if e[0] == k}; feat = np.lib.format.open_memmap(f"{OUT}/feat_{name}.npy", "w+", np.uint8, (len(want), S, S, 3)); bad = n = 0
        src = ((i, json.loads(l)["output"]) for i, l in enumerate(open(f"{SAGOGE}/{p}", "rb")) if i in want)
        with Pool(N) as pool, open(f"{OUT}/meta_{name}.jsonl", "w") as f:
            for i, a in pool.imap(work, src, chunksize=64):
                if a is None: bad += 1; a = np.full((S, S, 3), 255, np.uint8)
                feat[n] = a; n += 1; h, e = want[i]; f.write(json.dumps({"id": f"{k[0]}/{k[1]}_{k[2]}_{i}", "h": h, "n": e[2], "used": e[3]}) + "\n")
                if n % 200000 == 0: print(name, n, "/", len(want), flush=True)
        feat.flush(); print(name, "그림", n, "못 그림", bad, flush=True)


def load_lines(ids):
    """{SAgoge id: SVG}"""
    need = collections.defaultdict(dict); out = {}
    for i in ids: b, t, st, n = re.match(r"(\w+)/(\w+)_(stage\d)_(\d+)", i).groups(); need[b, t, st][int(n)] = i
    for k, w in need.items():
        for i, l in enumerate(open(f"{SAGOGE}/{RAW[k]}", "rb")):
            if i in w: out[w[i]] = json.loads(l)["output"]
    return out


def compare(job):
    """224 로 그려 [(SAgoge id, 평균 차이 0–255, 많이 다른 픽셀 비율, 그린 부분 중 다른 비율)]"""
    q, cands = job; out = []
    try: a = np.asarray(draw(q, BIG), np.int16)
    except Exception: return out
    for i, svg in cands:
        try: b = np.asarray(draw(svg, BIG), np.int16)
        except Exception: continue
        k = 255 / max(255 - int(a.min()), 8); u, v = (255 - (255 - x) * k for x in (a, b))          # 옅은 그림은 대비를 키워서 봄
        d = abs(u - v).max(2); ink = ((u.min(2) < 245) | (v.min(2) < 245)).sum(); out.append((i, float(abs(a - b).mean()), float((d > 40).mean()), float((d > 40).sum() / max(ink, 1))))
    return out


def search():
    import torch
    torch.set_num_threads(32); items = sarena(); uniq = {}
    for t, i, svg, png, _ in items: uniq.setdefault(norm(svg), svg)
    keys = list(uniq); q = [small(uniq[h]) for h in keys]; print("SArena 서로 다른 정답 SVG", len(keys), "못 그림", sum(x is None for x in q), flush=True)
    flat = [x is None or x.std() < 1 for x in q]; print("거의 한 색인 그림", sum(flat), flush=True)
    Q = torch.tensor(np.stack([np.zeros((S, S, 3), np.uint8) if x is None else x for x in q]).reshape(len(q), -1)).float() / 255; q2 = (Q ** 2).sum(1)
    best = torch.full((len(q), TOP), 1e9); who = torch.full((len(q), TOP), -1, dtype=torch.long); meta = []; base = 0
    for p in sorted(glob.glob(f"{OUT}/feat_*.npy")):
        F = np.load(p, mmap_mode="r"); meta += [json.loads(l) for l in open(p.replace("feat_", "meta_").replace(".npy", ".jsonl"))]
        for s in range(0, len(F), 20000):
            X = torch.tensor(np.array(F[s:s + 20000]).reshape(-1, S * S * 3)).float() / 255; D = q2[:, None] + (X ** 2).sum(1)[None] - 2 * Q @ X.T
            d, j = D.topk(min(TOP, D.shape[1]), largest=False); d, o = torch.cat([best, d], 1).sort(1); who = torch.cat([who, j + base + s], 1).gather(1, o)[:, :TOP]; best = d[:, :TOP]
        base += len(F); print(os.path.basename(p), len(F), flush=True)
    assert base == len(meta); best = (best.clamp(min=0) / (S * S * 3)).sqrt() * 255; near = [[(meta[int(w)]["id"], float(d), int(w)) for d, w in zip(best[a], who[a]) if d < 30] for a in range(len(keys))]
    svgs = load_lines({i for v in near for i, _, _ in v}); print("224 로 다시 볼 쌍", sum(map(len, near)), flush=True)
    with Pool(N) as pool: res = pool.map(compare, [(uniq[h], [(i, svgs[i]) for i, _, _ in v]) for h, v in zip(keys, near)], chunksize=8)
    by = collections.defaultdict(list)
    for t, i, svg, *_ in items: by[norm(svg)].append((t, i))
    with open(f"{OUT}/cand.jsonl", "w") as f:
        for h, v, r, fl in zip(keys, near, res, flat):
            rr = {x[0]: x[1:] for x in r}; f.write(json.dumps({"h": h, "items": by[h], "flat": bool(fl), "near": [{"id": i, "d32": round(d, 2), "mean": round(rr[i][0], 3), "bad": round(rr[i][1], 5), "ink": round(rr[i][2], 5), "same_text": meta[w]["h"] == h, "n": meta[w]["n"], "used": meta[w]["used"]} for i, d, w in v if i in rr]}) + "\n")
    print("끝", flush=True)


SVGTAG = re.compile(r"<svg\b.*?</svg>", re.S)


def scan_text(a):
    path, svgs = a; hit = collections.Counter(); n = 0
    for l in open(path, "rb"):
        r = json.loads(l); n += 1
        for s in {norm(x) for x in SVGTAG.findall("\n".join(str(v) for v in r.values() if isinstance(v, str)))}:
            if s in svgs: hit[s] += 1
    return path, n, dict(hit)


def cap(s): return re.sub(r"\W+", " ", s.split("Instruction:", 1)[-1].lower()).strip()


def scan_cap(a):
    k, caps = a; hit = collections.defaultdict(list)
    for i, l in enumerate(open(f"{SAGOGE}/{RAW[k]}", "rb")):
        c = cap(json.loads(l)["instruction"])
        if c in caps: hit[c].append(f"{k[0]}/{k[1]}_{k[2]}_{i}")
    return dict(hit)


def text():
    items = sarena(); svgs = {norm(x[2]) for x in items}; caps = {cap(x[4]) for x in items}; print("지시문 예", items[0][4][:200], "→", cap(items[0][4])[:100], flush=True)
    other = [p for p in glob.glob(f"{SAGOGE}/stage*/icon/edit/*.jsonl") + glob.glob(f"{SAGOGE}/stage*/icon/understanding/*.jsonl")]; res = {"svg": {}, "cap": collections.defaultdict(list)}
    with Pool(24) as pool:
        for p, n, h in pool.imap_unordered(scan_text, [(p, svgs) for p in other]): res["svg"][os.path.relpath(p, SAGOGE)] = h; print(os.path.relpath(p, SAGOGE), n, "겹친 SArena SVG", len(h), flush=True)
        for h in pool.imap_unordered(scan_cap, [(k, caps) for k in RAW]):
            for c, v in h.items(): res["cap"][c] += v
    json.dump(res, open(f"{OUT}/text.json", "w"), ensure_ascii=False); print("지시문이 같은 SArena 지시문", len(res["cap"]), "/", len(caps), flush=True)


def same(n): return n["ink"] <= .01 and n["mean"] <= 1


def lines_of(a):
    """원본 파일 하나에서 찾는 SVG 가 있는 줄 {줄 번호: 글자 해시}."""
    k, want = a; out = {}
    for i, l in enumerate(open(f"{SAGOGE}/{RAW[k]}", "rb")):
        h = norm(json.loads(l)["output"])
        if h in want: out[i] = h
    return k, out


def sheet(b, rows, svgs, gt):
    """새로 찾은 쌍: 왼쪽 SArena 정답 · 오른쪽 SAgoge. 빨간 테두리 = 학습 목록에 있음."""
    from PIL import ImageDraw, ImageFont
    W, C, R = (120, 8, 11) if b == "illustration" else (84, 11, 20); f = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", 12)
    for p in range(0, len(rows), C * R):
        part = rows[p:p + C * R]; im = Image.new("RGB", (C * (2 * W + 12) + 8, (len(part) + C - 1) // C * (W + 24) + 8), "white"); d = ImageDraw.Draw(im)
        for q, x in enumerate(part):
            u, v = 8 + q % C * (2 * W + 12), 6 + q // C * (W + 24); im.paste(draw(gt[x["h"]], W), (u, v)); im.paste(draw(svgs[x["pick"]], W), (u + W, v)); c = "#c00000" if x["used"] else "#a0a0a0"
            d.rectangle((u, v, u + 2 * W, v + W), outline=c, width=2 if x["used"] else 1); d.text((u, v + W + 3), "#" + x["id"], c if x["used"] else "#333", f)
        im.save(f"{OUT}/{b}_{p // (C * R) + 1}.png")


def report():
    items = sarena(); gt = {norm(x[2]): x[2] for x in items}; exact = {(x["task"], x["id"]): x for x in map(json.loads, open(f"{DATA}/overlap/items.jsonl"))}; cand = {c["h"]: c for c in map(json.loads, open(f"{OUT}/cand.jsonl"))}
    meta = {}
    for p in glob.glob(f"{OUT}/meta_*.jsonl"):
        for l in open(p): m = json.loads(l); meta[m["id"]] = m["h"]
    near = {h: {meta[n["id"]] for n in c["near"] if same(n)} if not c["flat"] else set() for h, c in cand.items()}; want = set().union(*near.values()); line = {}; lists = {}
    edit = collections.defaultdict(list)
    for p, h in json.load(open(f"{OUT}/text.json"))["svg"].items():
        for x in h: edit[x].append(p)
    with Pool(16) as pool:
        for k, o in pool.imap_unordered(lines_of, [(k, want) for k in RAW]): line.update({(*k, i): h for i, h in o.items()})
        for p, s in pool.imap_unordered(rows_of, train_files()): lists[p] = ({line[x] for x in s if x in line}, len(s))
    tr = set().union(*(s for p, (s, _) in lists.items() if os.path.basename(p).startswith("train"))); summ = {"문항": {}, "목록": {}}; out = []
    for t, i, svg, *_ in items:
        h = norm(svg); e = exact.get((t, i)); g = near[h]; c = summ["문항"].setdefault(t, collections.Counter()); c["전체"] += 1; gen = bool(g or e); used = bool(g & tr) or bool(e and e["used"]); ed = h in edit
        c["앞서 센 것"] += bool(e); c["생성 데이터에 있음"] += gen; c["새로 찾음"] += bool(g) and not e; c["생성 · 학습 목록에 있음"] += used; c["편집 · 이해 데이터에 있음"] += ed; c["편집 · 이해에만 있음"] += ed and not gen; c["SAgoge 어디든"] += gen or ed
        if gen or ed: out.append({"task": t, "id": i, "h": h, "exact": bool(e), "near": bool(g), "used": used, "edit": sorted(edit.get(h, [])), "pick": next((n["id"] for n in sorted(cand[h]["near"], key=lambda n: (n["ink"], n["mean"])) if same(n)), None)})
    for p, (s, n) in lists.items():
        if s: summ["목록"][p.split("/svg/data/")[-1]] = {"SAgoge 줄": n, **{t: sum(bool(near[norm(x[2])] & s) for x in items if x[0] == t) for t in ("icon/img2svg", "illustration/img2svg", "illustration/text2svg")}}
    with open(f"{OUT}/items.jsonl", "w") as f:
        for x in out: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    json.dump(summ, open(f"{OUT}/summary.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(summ["문항"], ensure_ascii=False, indent=1))
    for b in ("icon", "illustration"):
        rows = {x["h"]: x for x in out if x["task"].startswith(b) and x["near"] and not x["exact"]}; rows = sorted(rows.values(), key=lambda x: (not x["used"], int(x["id"]))); print(b, "새로 찾은 서로 다른 그림", len(rows), "· 학습 목록", sum(x["used"] for x in rows)); sheet(b, rows, load_lines({x["pick"] for x in rows}), gt)
        al = {x["h"]: x for x in out if x["task"].startswith(b)}; print(b, "서로 다른 그림: 생성", sum(x["near"] or x["exact"] for x in al.values()), "학습 목록", sum(x["used"] for x in al.values()), "어디든", len(al))


if __name__ == "__main__": {"render": render, "search": search, "text": text, "report": report}[sys.argv[1]]()
