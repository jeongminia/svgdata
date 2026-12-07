"""대시보드의 겹친 데이터 탭에 쓸 파일 만들기 (overlap_near report 와 overlap_model scaleup 다음에 실행).

  CUDA_VISIBLE_DEVICES= /DATA/jeongmin/envs/svgeval/bin/python -m preprocess.overlap_dash

SArena 문항 하나가 한 줄이다. 두 과제의 번호와 정답 SVG 가 같으면 합친다.
kind: file = PNG 파일이나 SVG 글자가 같음, draw = 글자는 다르지만 그리면 같음, edit = SAgoge 편집 · 이해 데이터에만 있음
출력: data/overlap/dash.jsonl
"""
import collections, json
from multiprocessing import Pool

from common.io import instruction_of
from common.paths import DATA, MEDIA, SAGOGE
from preprocess.overlap_model import tables
from preprocess.overlap_near import OUT as NEAR, sarena
from preprocess.overlap_report import norm
from preprocess.sample_sagoge import RAW


def scan(a):
    k, want, png, pngs = a; out = []
    for i, l in enumerate(open(f"{SAGOGE}/{RAW[k]}", "rb")):
        r = json.loads(l); im = r.get("images") or []; h = norm(r["output"]); m = png.get(f"{k[2]}/{im[0]}") if im else None
        if h in want or m in pngs: out.append({"id": f"{k[0]}/{k[1]}_{k[2]}_{i}", "h": h, "m": m, "svg": r["output"], "instruction": instruction_of(r["instruction"]), "image": f"{MEDIA}/{k[2]}/{im[0]}" if im else None})
    return out


def main():
    near, by_item, blank, png = tables(); found = {(x["task"], x["id"]): x for x in map(json.loads, open(f"{NEAR}/items.jsonl"))}; su = {(x["task"], x["id"]) for x in map(json.loads, open(f"{DATA}/overlap/model/scaleup.jsonl"))}
    with Pool(6) as p: rows = [x for o in p.map(scan, [(k, set().union(*near.values()), png, set(by_item.values()) - blank) for k in RAW]) for x in o]
    by_h, by_p = collections.defaultdict(list), collections.defaultdict(list)
    for x in rows: by_h[x["h"]].append(x); by_p[x["m"]].append(x)
    out = {}
    for t, i, svg, path, ins in sarena():
        f = found.get((t, i))
        if not f: continue
        b, task = t.split("/"); h = f["h"]; e = out.get((b, i, h))
        if not e:
            e = out[b, i, h] = {"bench": b, "id": i, "tasks": [], "gt_image": path, "gt_svg_text": svg, "instruction": instruction_of(ins), "exact": False, "gen": False, "used": False, "scaleup": False, "edit": f["edit"], "m": {}}
        m = by_item.get(f"icon/{i}" if b == "icon" else f"{t}/{i}"); hit = (by_p.get(m, []) if m and m not in blank else []) + [x for g in sorted(near[h], key=near[h].get) for x in by_h.get(g, [])]
        for x in hit: e["m"].setdefault(x["id"], x)
        e["tasks"].append(task); e["exact"] |= f["exact"]; e["gen"] |= f["exact"] or f["near"]; e["used"] |= f["used"]; e["scaleup"] |= (t, i) in su
    n = collections.Counter()
    with open(f"{DATA}/overlap/dash.jsonl", "w") as w:
        for e in out.values():
            m = list(e.pop("m").values()); e["kind"] = "file" if e.pop("exact") else "draw" if e["gen"] else "edit"; assert bool(m) == e.pop("gen"), (e["bench"], e["id"])
            s = m[0] if m else {"id": None, "svg": e["gt_svg_text"], "instruction": "", "image": None}          # 편집 · 이해 데이터는 SVG 글자가 정답과 같음
            e["sagoge"] = {k: s[k] for k in ("id", "svg", "instruction", "image")}; e["sagoge_ids"] = [x["id"] for x in m[:50]]; e["n_sagoge"] = len(m)
            n[e["bench"], e["kind"]] += 1; n[e["bench"], "scaleup"] += e["scaleup"]; n[e["bench"], "이 서버 학습 목록"] += e["used"]; w.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(dict(n))


if __name__ == "__main__": main()
