"""SArena 평가 그림과 완전히 같은 SAgoge 학습 그림 찾기 1단계: PNG 파일 md5 대조.

  python3 -m preprocess.overlap

media.tar.gz 를 한 번 훑는다 (파일 수백만 개를 하나씩 여는 것보다 빠름). 크기가 같은 파일만 md5 를 계산한다.
출력: data/overlap/png.json = {SAgoge 그림 경로: md5} 와 {md5: [SArena 종류/과제/id]}
"""
import collections, hashlib, json, os, tarfile

from common.paths import DATA, SAGOGE, SARENA

SETS = {"icon": f"{SARENA}/Icon/generation/images", "illustration/img2svg": f"{SARENA}/illustration/images", "illustration/text2svg": f"{SARENA}/illustration/text2svg_references/images"}


def main():
    sarena = collections.defaultdict(list); sizes = set()
    for k, d in SETS.items():
        for f in os.listdir(d):
            b = open(f"{d}/{f}", "rb").read(); sizes.add(len(b)); sarena[hashlib.md5(b).hexdigest()].append(f"{k}/{f[:-4]}")
    hit = {}; n = collections.Counter()
    with tarfile.open(f"{SAGOGE}/media.tar.gz", "r|gz") as t:
        for m in t:
            t.members = []          # 목록을 쌓지 않음
            if not m.isfile(): continue
            parts = m.name.split("/"); n["/".join(parts[-3:-1])] += 1
            if m.size in sizes:
                h = hashlib.md5(t.extractfile(m).read()).hexdigest()
                if h in sarena: hit["/".join(parts[-3:])] = h
            if sum(n.values()) % 200000 == 0: print(dict(n), "겹침", len(hit), flush=True)
    json.dump({"files": n, "sagoge": hit, "sarena": sarena}, open(f"{DATA}/overlap/png.json", "w"), ensure_ascii=False)
    print("끝", dict(n), "겹친 SAgoge 파일", len(hit), "SArena 서로 다른 그림", len(sarena), flush=True)


if __name__ == "__main__": main()
