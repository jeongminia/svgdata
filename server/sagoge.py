"""SAgoge 표본 읽기 (preprocess/sample_sagoge.py 가 만든 data/*.jsonl)."""
import functools, glob, json, os, re

from common.io import jsonl
from common.paths import DATA

ELEMENT = re.compile(r"<(?:path|rect|circle|ellipse|line|polyline|polygon|text|image|use)\b")          # 그리는 요소


@functools.lru_cache(None)
def sagoge(bench, task, stage):
    p = f"{DATA}/sagoge_{bench}_{task}_{stage}.jsonl"
    if not os.path.exists(p): return [], {}
    meta = {}; mp = p.replace(".jsonl", ".meta.json")
    if os.path.exists(mp): meta = json.load(open(mp))
    items = jsonl(p)
    for x in items: x["n_el"] = len(ELEMENT.findall(x["svg"]))
    return items, meta


@functools.lru_cache(None)
def by_id():
    """모든 표본: id → 문항."""
    names = [os.path.basename(p)[len("sagoge_"):-len(".jsonl")].split("_") for p in glob.glob(f"{DATA}/sagoge_*.jsonl")]
    return {x["id"]: x for n in names for x in sagoge(*n)[0]}
