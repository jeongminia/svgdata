"""SArena 문항 읽기 (정답 그림 · 지시문 · 캡션)."""
import functools, os

from common.io import instruction_of, jsonl
from common.paths import BENCH_DIR


@functools.lru_cache(None)
def sarena(bench, task):
    """SArena 문항: id, 지시문, 정답 그림 · svg 경로, 캡션."""
    d = BENCH_DIR[bench]
    if bench == "illustration" and task == "text2svg": gt = f"{d}/text2svg_references"      # 384개가 img2svg 그림과 다름 → 수정판 기준 그림
    else: gt = d
    cap = {}
    cp = f"{gt}/caption.jsonl"
    if os.path.exists(cp):
        for r in jsonl(cp): cap[os.path.splitext(r["image"])[0]] = " ".join(c.get("generated_text", "").strip() for c in r.get("caption", []))
    items = []
    for r in jsonl(f"{d}/{task}.jsonl"):
        i = str(r["id"])
        items.append({"id": i, "instruction": instruction_of(r["conversations"][0]["value"]), "gt_svg_text": r["conversations"][1]["value"],
                      "gt_image": f"{gt}/images/{i}.png", "gt_svg": f"{gt}/svg/{i}.svg", "caption": cap.get(i, "")})
    return items
