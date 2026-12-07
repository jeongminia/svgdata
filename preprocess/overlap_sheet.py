"""일러스트에서 SArena 와 겹친 문항을 모두 그림으로 모은다 (overlap_report 다음에 실행, cairosvg · Pillow 필요).

  /DATA/jeongmin/envs/svgeval/bin/python -m preprocess.overlap_sheet
출력: data/overlap/illustration_<쪽>.png
"""
import collections, io, json, re

import cairosvg
from PIL import Image, ImageDraw, ImageFont

from common.paths import BENCH_DIR, DATA, MEDIA, SAGOGE
from preprocess.sample_sagoge import RAW

ILLU = BENCH_DIR["illustration"]; GT = {"img2svg": ILLU, "text2svg": f"{ILLU}/text2svg_references"}
FONT = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"; S = 190; GAP = 8; ROWS = 8; HEAD = 34; CAP = 44; BLOCK = 4 * (S + GAP) + 24


def render(svg):
    try: return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=S, output_height=S, background_color="white"))).convert("RGB")
    except Exception: return None


def main():
    items = [x for x in map(json.loads, open(f"{DATA}/overlap/items.jsonl")) if x["task"].startswith("illustration/")]
    merged = {}          # 정답 SVG 가 같으면 한 칸으로 (과제마다 id 가 다를 수 있음)
    for x in items:
        t = x["task"].split("/")[1]; svg = open(f"{GT[t]}/svg/{x['id']}.svg").read(); m = merged.setdefault(" ".join(svg.split()), {"id": x["id"], "svg": svg, "tasks": [], "ids": {}, "png": {}, "same_svg": False, "used": False, "sagoge": set()})
        m["tasks"].append(t); m["ids"].setdefault(t, []).append(x["id"]); m["png"][t] = x["png"]; m["same_svg"] |= x["svg"]; m["used"] |= x["used"]; m["sagoge"] |= set(x["sagoge"])
    need = collections.defaultdict(dict)
    for m in merged.values():
        m["pick"] = sorted(m["sagoge"], key=lambda i: ("/img2svg" not in i, "illustration" not in i, i))[0]          # 입력 그림이 있는 쪽 먼저
        b, t, st, n = re.match(r"(\w+)/(\w+)_(stage\d)_(\d+)", m["pick"]).groups(); need[b, t, st][int(n)] = m["pick"]
    raw = {}
    for k, want in need.items():
        with open(f"{SAGOGE}/{RAW[k]}", "rb") as f:
            for i, l in enumerate(f):
                if i in want: raw[want[i]] = (json.loads(l), k[2])
    rows = sorted(merged.values(), key=lambda m: (not m["used"], int(m["id"]))); f1, f2 = ImageFont.truetype(FONT, 14), ImageFont.truetype(FONT, 12); per = ROWS * 2; pages = (len(rows) + per - 1) // per
    for p in range(pages):
        part = rows[p * per:(p + 1) * per]; nr = (len(part) + 1) // 2; im = Image.new("RGB", (2 * BLOCK, HEAD + nr * (S + CAP)), "white"); d = ImageDraw.Draw(im)
        for c in range(2):
            for j, h in enumerate(("SAgoge 입력 그림", "SArena 평가 그림", "SAgoge 원본 SVG", "SArena 정답 SVG")): d.text((10 + c * BLOCK + j * (S + GAP), 9), h, "black", f1)
        for q, m in enumerate(part):
            x0 = 10 + (q % 2) * BLOCK; y0 = HEAD + (q // 2) * (S + CAP); r, st = raw[m["pick"]]; t = m["tasks"][0]; ims = r.get("images") or []
            cells = [Image.open(f"{MEDIA}/{st}/{ims[0]}").convert("RGB").resize((S, S)) if ims else None, Image.open(f"{GT[t]}/images/{m['id']}.png").convert("RGB").resize((S, S)), render(r["output"]), render(m["svg"])]
            for j, c in enumerate(cells):
                x = x0 + j * (S + GAP)
                if c: im.paste(c, (x, y0))
                else: d.text((x + 60, y0 + 85), "그림 없음", "gray", f1)
                d.rectangle((x, y0, x + S, y0 + S), outline="#b5b5b5")
            same = " · ".join(n for n, v in (("PNG 같음", any(m["png"].values())), ("SVG 글자 같음", m["same_svg"])) if v)
            d.text((x0, y0 + S + 3), "SArena " + " · ".join(f"{t} #{', #'.join(v)}" for t, v in sorted(m["ids"].items())) + f"  =  {m['pick']}", "#222", f2)
            d.text((x0, y0 + S + 19), same + ("   [학습 목록에 있음]" if m["used"] else ""), "#b00000" if m["used"] else "#666", f2)
        im.save(f"{DATA}/overlap/illustration_{p + 1}.png")
    print("겹친 문항", len(items), "· 서로 다른 그림", len(rows), "· 학습 목록에 있음", sum(m["used"] for m in rows), "· 쪽", pages, collections.Counter(tuple(sorted(m["tasks"])) for m in rows), "| id:", [m["ids"] for m in rows if m["used"]])


if __name__ == "__main__": main()
