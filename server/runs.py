"""모델 출력과 점수 읽기 (eval_runs)."""
import functools, json, os

from common.io import jsonl
from common.paths import EVAL


@functools.lru_cache(None)
def runs(bench, task):
    """eval_runs/<run>/<bench>/result.json 을 읽어, 이 과제의 출력 폴더와 점수를 모은다."""
    out = []
    for run in sorted(os.listdir(EVAL)):
        rp = f"{EVAL}/{run}/{bench}/result.json"; mp = f"{EVAL}/{run}/{bench}/meta.json"
        res = json.load(open(rp)) if os.path.exists(rp) else {}
        meta = json.load(open(mp)) if os.path.exists(mp) else {}
        d = (res.get("dirs") or {}).get(task) or f"{EVAL}/{run}/{bench}/{task}"
        has_img = os.path.isdir(f"{d}/images"); sc = res.get(task) or {}
        if isinstance(sc.get("official"), dict): sc = {**{k: v for k, v in sc.items() if not isinstance(v, dict)}, **sc["official"]}
        if not has_img and not sc: continue
        out.append({"run": run, "dir": d, "images": has_img, "n_images": len(os.listdir(f"{d}/images")) if has_img else 0,
                    "scores": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in sc.items()},
                    "note": res.get("note") or meta.get("note") or "", "decoding": res.get("decoding") or meta.get("decoding") or "",
                    "source": res.get("source", "ours"), "scored": res.get("scored", "")})
    return out


@functools.lru_cache(None)
def answers(run_dir):
    p = f"{run_dir}/output.jsonl"
    if not os.path.exists(p): return {}
    return {str(r["id"]): r for r in jsonl(p)}
