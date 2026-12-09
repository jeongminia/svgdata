"""데이터 · 화면 경로를 한곳에 모은다."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WEB = f"{HERE}/web"; DATA = os.environ.get("SVGDATA_DATA", f"{HERE}/data")
SVG = "/DATA/jeongmin/svg"
SAGOGE = f"{SVG}/data/SAgoge"; MEDIA = f"{SAGOGE}/media/media"
SARENA = f"{SVG}/data/SArena_v2/zip"          # 저자 수정판 (11/07). 일러스트 text2svg 정답은 text2svg_references/
EVAL = f"{SVG}/eval_runs"
OURS = f"{SVG}/data/train300k"          # ours300K: 우리 학습 데이터 (mysvg scripts/run/build.py 가 만듦)
ALLOW = [f"{SVG}/data/SArena_v2", f"{SAGOGE}/media", EVAL, f"{SVG}/outputs"]          # 브라우저에 줄 수 있는 폴더
BENCH_DIR = {"icon": f"{SARENA}/Icon/generation", "illustration": f"{SARENA}/illustration"}
