"""SAgoge 표본 읽기 (preprocess/sample_sagoge.py 가 만든 data/*.jsonl)."""
import functools, json, os

from common.io import jsonl
from common.paths import DATA


@functools.lru_cache(None)
def sagoge(bench, task, stage):
    p = f"{DATA}/sagoge_{bench}_{task}_{stage}.jsonl"
    if not os.path.exists(p): return [], {}
    meta = {}; mp = p.replace(".jsonl", ".meta.json")
    if os.path.exists(mp): meta = json.load(open(mp))
    return jsonl(p), meta
