"""SAgoge 와 SArena 에 같이 들어 있는 그림 읽기 (preprocess/overlap_dash.py 가 만든 data/overlap/dash.jsonl)."""
import collections, functools, os

from common.io import jsonl
from common.paths import DATA


@functools.lru_cache(None)
def overlap():
    p = f"{DATA}/overlap/dash.jsonl"
    return sorted(jsonl(p), key=lambda x: (x["bench"], int(x["id"]), x["tasks"])) if os.path.exists(p) else []


def trained(x, v):
    return {"scaleup": x["scaleup"], "local": x["used"], "any": x["scaleup"] or x["used"], "none": not (x["scaleup"] or x["used"])}.get(v, True)


def found(x, ql):
    if ql.lstrip("#").isdigit(): return x["id"] == ql.lstrip("#")          # 숫자만 넣으면 SArena 번호
    return not ql or ql in x["instruction"].lower() or any(ql in i for i in x["sagoge_ids"])


def search(q):
    """(조건에 맞는 문항, 종류 · 겹친 방식별 개수). 개수에는 겹친 방식과 종류 조건을 넣지 않는다."""
    task, ql = q.get("task"), q.get("q", "").lower()
    items = [x for x in overlap() if (not task or task in x["tasks"]) and trained(x, q.get("trained")) and found(x, ql)]
    n = collections.defaultdict(collections.Counter)
    for x in items: n[x["bench"]][x["kind"]] += 1
    return [x for x in items if q.get("bench") in (None, "", x["bench"]) and q.get("kind") in (None, "", x["kind"])], n
