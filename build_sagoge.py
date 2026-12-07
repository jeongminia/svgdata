"""SAgoge 원본에서 보기용 표본을 뽑는다 (한 번만 실행).

출력: data/sagoge_{bench}_{task}_{stage}.jsonl (data → /DATA/jeongmin/svg/data/svgdata_dash)
한 줄: {id, bench, task, stage, line, instruction, svg, image, used}
id 는 mysvg sagoge.py 규칙 그대로 {task}_{stage}_{줄번호} (예: icon/text2svg_stage1_1088304).
used = 이미 학습에 쓴 문항 (s2_icon · s8_copy 50K 묶음).
"""
import argparse, json, os, random, re, sys

ROOT = "/DATA/jeongmin/svg/data/SAgoge"
RAW = {("icon", "text2svg", "stage1"): "stage1/icon/generation/text2svg/text2svg_alpaca.jsonl",
       ("icon", "text2svg", "stage2"): "stage2/icon/generation/text2svg/text2svg_alpaca.jsonl",
       ("icon", "img2svg", "stage1"): "stage1/icon/generation/img2svg/img2svg_alpaca.jsonl",
       ("icon", "img2svg", "stage2"): "stage2/icon/generation/img2svg/img2svg_alpaca.jsonl",
       ("illustration", "text2svg", "stage2"): "stage2/illustration/text2svg/text2svg_alpaca.jsonl",
       ("illustration", "img2svg", "stage2"): "stage2/illustration/img2svg/img2svg_alpaca.jsonl"}
USED = ["/DATA/jeongmin/svg/data/s2_icon/grid05/train.jsonl", "/DATA/jeongmin/svg/data/s2_icon/grid05/val.jsonl",
        "/DATA/jeongmin/svg/data/s8_copy/conv/grid05/train.jsonl", "/DATA/jeongmin/svg/data/s8_copy/conv/grid05/val.jsonl"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def instruction_of(raw):
    t = raw["instruction"].replace("<image>", "")
    m = re.search(r"Instruction:\s*(.*)", t, re.S)
    return (m.group(1) if m else t).strip()


def used_ids():
    s = set()
    for f in USED:
        if os.path.exists(f):
            for l in open(f): s.add(json.loads(l)["id"])
    return s


def sample(bench, task, stage, n, seed):
    """저수지 표본: 한 번 읽으면서 n 줄을 고르고, 줄 번호를 기억한다."""
    rng = random.Random(seed); keep = []; path = f"{ROOT}/{RAW[bench, task, stage]}"
    with open(path, "rb") as f:
        for i, l in enumerate(f):
            if i < n: keep.append((i, l))
            else:
                j = rng.randrange(i + 1)
                if j < n: keep[j] = (i, l)
    keep.sort(); total = i + 1
    return keep, total


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bench"); ap.add_argument("--task"); ap.add_argument("--stage")
    ap.add_argument("--n", type=int, default=3000); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    keep, total = sample(a.bench, a.task, a.stage, a.n, a.seed); used = used_ids(); tid = f"{a.bench}/{a.task}"
    os.makedirs(OUT, exist_ok=True); out = f"{OUT}/sagoge_{a.bench}_{a.task}_{a.stage}.jsonl"; n_img = 0
    with open(out, "w") as f:
        for i, l in keep:
            raw = json.loads(l); imgs = raw.get("images") or []; iid = f"{tid}_{a.stage}_{i}"
            img = f"{a.stage}/{imgs[0]}" if imgs else None; n_img += bool(img)
            f.write(json.dumps({"id": iid, "bench": a.bench, "task": a.task, "stage": a.stage, "line": i, "instruction": instruction_of(raw),
                                "svg": raw["output"], "image": img, "used": iid in used}, ensure_ascii=False) + "\n")
    json.dump({"total": total, "sampled": len(keep), "with_image": n_img, "seed": a.seed},
              open(out.replace(".jsonl", ".meta.json"), "w"), indent=1)
    print(a.bench, a.task, a.stage, "원본", total, "표본", len(keep), "그림 있음", n_img, file=sys.stderr)


if __name__ == "__main__": main()
