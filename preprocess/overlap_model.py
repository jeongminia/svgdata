"""모델 하나의 학습 목록에 들어간 SArena 그림을 세고 나란히 그린다 (overlap_exclude wide 다음에 실행).

  CUDA_VISIBLE_DEVICES= /DATA/jeongmin/envs/svgeval/bin/python -m preprocess.overlap_model <이름> <학습 id 목록 또는 train.jsonl>

같은 그림 = overlap_near 의 기준 또는 PNG 파일 · SVG 글자가 같음.
출력: data/overlap/model/<이름>.jsonl · <이름>_<종류>_<쪽>.png (왼쪽 SArena 정답 · 오른쪽 학습에 쓴 SAgoge 원본 SVG)
"""
import collections, glob, json, os, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFont

from common.paths import DATA, SAGOGE
from preprocess.mark_used import ID, rows_of
from preprocess.overlap_near import OUT as NEAR, draw, same, sarena
from preprocess.overlap_report import norm
from preprocess.sample_sagoge import RAW

OUT = f"{DATA}/overlap/model"; FONT = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"


def scan(a):
    """학습에 쓴 줄 중 SArena 와 같은 것 [(id, 글자 해시, png md5, SVG)]."""
    k, rows, want, png, pngs = a; out = []
    for i, l in enumerate(open(f"{SAGOGE}/{RAW[k]}", "rb")):
        if i not in rows: continue
        r = json.loads(l); im = r.get("images") or []; h = norm(r["output"]); m = png.get(f"{k[2]}/{im[0]}") if im else None
        if h in want or m in pngs: out.append((f"{k[0]}/{k[1]}_{k[2]}_{i}", h, m, r["output"]))
    return out


def tables():
    """({정답 해시: {같은 그림의 SAgoge 해시: 차이}}, {SArena 문항: png md5}, 빈 그림 md5, {SAgoge 그림: png md5})"""
    J = json.load(open(f"{DATA}/overlap/png.json")); blank = {h for h, n in collections.Counter(J["sagoge"].values()).items() if n > 1000}
    meta = {m["id"]: m["h"] for p in glob.glob(f"{NEAR}/meta_*.jsonl") for m in map(json.loads, open(p))}
    near = {c["h"]: {} if c["flat"] else {c["h"]: 0., **{meta[n["id"]]: n["ink"] for n in c["near"] if same(n)}} for c in map(json.loads, open(f"{NEAR}/cand.jsonl"))}
    for x in map(json.loads, open(f"{NEAR}/wide.jsonl")): near[x["h"]].update({h: 1. for h in x["same"] if h not in near[x["h"]]})          # 가까운 20개 밖에서 찾은 같은 그림은 뒤에 둔다
    return near, {i: h for h, v in J["sarena"].items() for i in v}, blank, J["sagoge"]


def main(name, path):
    rows = collections.defaultdict(set); os.makedirs(OUT, exist_ok=True)
    ids = rows_of(path)[1] if path.endswith(".jsonl") else {(b.decode(), t.decode(), s.decode(), int(i)) for l in open(path, "rb") if not l.startswith(b"#") for b, t, s, i in ID.findall(l)}
    for b, t, s, i in ids: rows[b, t, s].add(i)
    near, by_item, blank, png = tables(); want = set().union(*near.values())
    with Pool(6) as p: hit = [x for o in p.map(scan, [(k, rows[k], want, png, set(by_item.values()) - blank) for k in RAW]) for x in o]
    by_h, by_p = collections.defaultdict(list), collections.defaultdict(list)
    for x in hit: by_h[x[1]].append(x); by_p[x[2]].append(x)
    res = []
    for t, i, svg, *_ in sarena():
        h = norm(svg); m = by_item.get(f"icon/{i}" if t.startswith("icon") else f"{t}/{i}"); a = by_p.get(m, []) if m and m not in blank else []; b = [x for g in sorted(near[h], key=near[h].get) for x in by_h.get(g, [])]
        if a or b: res.append({"task": t, "id": i, "exact": bool(a) or h in by_h, "sagoge": sorted({x[0] for x in a + b}), "pick": (a + b)[0][0], "svg": svg, "svg_train": (a + b)[0][3]})
    with open(f"{OUT}/{name}.jsonl", "w") as f:
        for x in res: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    f1, f2 = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 11)
    for b in ("illustration", "icon"):
        one = collections.defaultdict(list)
        for x in res:
            if x["task"].startswith(b): one[x["id"], norm(x["svg"])].append(x)
        cells = [v[0] for _, v in sorted(one.items(), key=lambda kv: int(kv[0][0]))]; print(name, b, dict(collections.Counter(x["task"] for x in res if x["task"].startswith(b))), "그린 쌍", len(cells), "두 과제 모두", sum(len(v) == 2 for v in one.values()))
        W, C, R = (150, 6, 7) if b == "illustration" else (110, 8, 12); GW, GH = 2 * W + 16, W + 38
        for p in range(0, len(cells), C * R):
            part = cells[p:p + C * R]; im = Image.new("RGB", (C * GW + 8, (len(part) + C - 1) // C * GH + 40), "white"); d = ImageDraw.Draw(im); d.text((10, 9), f"{name} 학습에 들어간 SArena {'일러스트' if b == 'illustration' else '아이콘'} {p + 1}–{p + len(part)} / {len(cells)}   (왼쪽 SArena 정답 · 오른쪽 학습에 쓴 SAgoge)", "black", f1)
            for q, x in enumerate(part):
                u, v = 8 + q % C * GW, 36 + q // C * GH; im.paste(draw(x["svg"], W), (u, v)); im.paste(draw(x["svg_train"], W), (u + W, v)); d.rectangle((u, v, u + 2 * W, v + W), outline="#909090"); d.line((u + W, v, u + W, v + W), "#d8d8d8")
                d.text((u, v + W + 2), f"SArena #{x['id']}", "black", f2); d.text((u, v + W + 16), x["pick"], "#666", f2)
            im.save(f"{OUT}/{name}_{b}_{p // (C * R) + 1}.png")


if __name__ == "__main__": main(*sys.argv[1:3])
