"""ours300K (우리 학습 데이터 300K) 를 대시보드에서 보기 위한 색인을 만든다.

  /DATA/jeongmin/envs/svgdata/bin/python -m preprocess.ours_index      (데이터가 바뀔 때마다 다시 실행. CPU 만, 약 5분. 토큰을 세느라 transformers 가 있는 환경)

읽는 곳: /DATA/jeongmin/svg/data/train300k/{icon,illustration}/{train,val}.jsonl, replaced.jsonl, sarena_{도메인}.json
출력: data/ours300k/index_{도메인}.jsonl, data/ours300k/meta.json
한 줄: {id, task, split, i (파일 안 순서), bin, paths, parts, tok, raw_tok, ssim, ins, image, off (학습 파일 위치), raw (SAgoge 원본 파일 이름), raw_off (원본 줄 위치), replaced}
tok 은 우리 답, raw_tok 은 SAgoge 원본 SVG 의 토큰 수 (둘 다 학습 토크나이저 Qwen3.5-9B-irtok 로 셈).
답 · 원본 SVG 는 색인에 넣지 않고, 화면이 문항을 보여 줄 때 위치 (off · raw_off) 로 바로 읽는다.
"""
import collections, json, os, re, time

from common.io import instruction_of
from common.paths import DATA, OURS, SAGOGE
from preprocess.sample_sagoge import RAW

TOK = "/DATA/jeongmin/svg/models/Qwen3.5-9B-irtok"
ID = re.compile(r"(icon|illustration)/(img2svg|text2svg)_(stage\d)_(\d+)$")


def main():
    t0 = time.time(); out = f"{DATA}/ours300k"; os.makedirs(out, exist_ok=True); meta = {"built": time.strftime("%m/%d %H:%M"), "files": {}, "domains": {}}
    need = collections.defaultdict(dict)                      # 원본 파일 → {줄 번호: (도메인, 색인 자리)}
    rows = {}
    for dom in ("icon", "illustration"):
        rep = set()
        rp = f"{OURS}/{dom}/replaced.jsonl"
        if os.path.exists(rp): rep = {json.loads(l)["넣은 문항"] for l in open(rp)}
        rs = []
        for split in ("train", "val"):
            p = f"{OURS}/{dom}/{split}.jsonl"; s = os.stat(p); meta["files"][p] = [s.st_size, s.st_mtime]
            with open(p, "rb") as f:
                off = 0
                for i, l in enumerate(f):
                    r = json.loads(l); c = r["messages"][0]["content"]
                    img = next((x["image"] for x in c if x.get("type") == "image"), None)
                    task, stage, line = ID.match(r["id"]).group(2, 3, 4)
                    rs.append({"id": r["id"], "task": task, "split": split, "i": i, "bin": r["bin"], "paths": r["paths"], "parts": r["parts"], "tok": r["tok"], "ssim": r["ssim"],
                               "raw_tok": None, "ins": instruction_of(c[-1]["text"]) if task == "text2svg" else "", "image": img, "off": off, "raw": RAW[dom, task, stage], "raw_off": None, "replaced": r["id"] in rep})
                    need[RAW[dom, task, stage]][int(line)] = (dom, len(rs) - 1); off += len(l)
        rows[dom] = rs
        sar = json.load(open(f"{OURS}/sarena_{dom}.json"))
        meta["domains"][dom] = {"bins": sar["구간"], "sarena_pct": sar["비율 %"], "replaced": len(rep)}
        print(f"{dom}: {len(rs):,}개 · {time.time() - t0:.0f}s", flush=True)
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(TOK)
    for raw, want in need.items():                            # 원본 SAgoge 의 줄 위치와 원본 SVG 토큰 수 (한 번씩 훑음)
        last = max(want); got = []
        with open(f"{SAGOGE}/{raw}", "rb") as f:
            off = 0
            for k, l in enumerate(f):
                if k in want: d, j = want[k]; rows[d][j]["raw_off"] = off; got.append((d, j, json.loads(l)["output"]))
                if k >= last: break
                off += len(l)
        for s in range(0, len(got), 2000):
            ch = got[s:s + 2000]
            for (d, j, _), ids in zip(ch, tok([x for _, _, x in ch])["input_ids"]): rows[d][j]["raw_tok"] = len(ids)
        print(f"원본 {raw}: {len(want):,}줄 · {time.time() - t0:.0f}s", flush=True)
    for dom, rs in rows.items():
        with open(f"{out}/index_{dom}.jsonl.tmp", "w") as f:
            for r in rs: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(f"{out}/index_{dom}.jsonl.tmp", f"{out}/index_{dom}.jsonl")
    json.dump(meta, open(f"{out}/meta.json", "w"), ensure_ascii=False, indent=1)
    print(f"끝 {time.time() - t0:.0f}s → {out}")


if __name__ == "__main__":
    main()
