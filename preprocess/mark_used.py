"""표본마다 학습에 쓴 적이 있는지 표시한다 (sample_sagoge 다음에 실행).

  python3 -m preprocess.mark_used

기준: 이 서버의 학습 · 검증 목록 (data/**/train*.jsonl · val*.jsonl) 에 한 번이라도 들어간 SVG 면 used = true.
src_train.jsonl 처럼 다른 이름으로 시작하는 파일은 후보 모음이라 보지 않는다.
같은 SVG 가 과제마다 다른 줄에 있으므로 id 가 아니라 원본 SVG 의 md5 로 대조한다.
scaleup 의 학습 id 는 models/scaleup-merged/data/train_ids.txt 에 있고, 여기서는 보지 않는다.
"""
import glob, hashlib, json, os, re, subprocess
from collections import defaultdict
from multiprocessing import Pool

from common.paths import DATA, SAGOGE, SVG
from preprocess.sample_sagoge import RAW

ID = re.compile(rb"(icon|illustration)/(text2svg|img2svg)_(stage[12])_(\d+)")
EDIT_ID = re.compile(rb'"id": "illuedit/\w+/(text2svg|img2svg)_(stage[12])_(\d+)')
SKIP = ("/SAgoge/", "/SArena", "/svgdata_dash", "/sagoge_edit", "/sarena_edit", "/cand/")          # 원본 · 벤치마크 · 후보 · 편집 전용


def md5(svg): return hashlib.md5(svg.encode()).hexdigest()


def train_files():
    out = subprocess.run(["find", "-L", f"{SVG}/data", "-name", "SAgoge", "-prune", "-o", "-type", "f", "-name", "*.jsonl", "-print"], capture_output=True, text=True).stdout.split("\n")
    return sorted({os.path.realpath(p) for p in out if p and re.match(r"train|val", os.path.basename(p)) and not any(s in p for s in SKIP)})


def rows_of(path):
    """학습 목록 하나 → {(종류, 과제, stage, 줄번호)}. id · src · src_id 는 줄 앞쪽에 있다."""
    s = set()
    with open(path, "rb") as f:
        for l in f:
            head = l[:500].split(b'"messages"')[0]
            for b, t, st, i in ID.findall(head): s.add((b.decode(), t.decode(), st.decode(), int(i)))
            for t, st, i in EDIT_ID.findall(head): s.add(("illustration", t.decode(), st.decode(), int(i)))
    return path, s


def hits(job):
    """원본 파일 하나에서 학습에 쓴 줄의 md5 중 표본에 있는 것."""
    key, rows, want = job; out = set()
    with open(f"{SAGOGE}/{RAW[key]}", "rb") as f:
        for i, l in enumerate(f):
            if i in rows:
                h = md5(json.loads(l)["output"])
                if h in want: out.add(h)
    return out


def main():
    files = sorted(glob.glob(f"{DATA}/sagoge_*.jsonl")); items = {p: [json.loads(l) for l in open(p)] for p in files}
    want = {md5(x["svg"]) for v in items.values() for x in v}; rows = defaultdict(set); lists = train_files(); n_lists = 0
    with Pool(16) as pool:
        for p, s in pool.imap_unordered(rows_of, lists):
            n_lists += bool(s)
            for b, t, st, i in s: rows[b, t, st].add(i)
        used = set().union(*pool.imap_unordered(hits, [(k, rows[k], want) for k in RAW]))
    print(f"학습 · 검증 목록 {n_lists}개 (찾은 파일 {len(lists)}개)")
    for p, v in items.items():
        for x in v: x["used"] = md5(x["svg"]) in used
        with open(p + ".tmp", "w") as f:
            for x in v: f.write(json.dumps(x, ensure_ascii=False) + "\n")
        os.replace(p + ".tmp", p)
        k = (v[0]["bench"], v[0]["task"], v[0]["stage"]); direct = sum(x["line"] in rows[k] for x in v)
        print(*k, f"원본 중 학습에 쓴 줄 {len(rows[k])} · 표본 {len(v)} · id 로 쓴 것 {direct} · SVG 로 쓴 것 {sum(x['used'] for x in v)}")


if __name__ == "__main__": main()
