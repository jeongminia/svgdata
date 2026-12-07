# svgdata — 데이터 · 벤치마크 보기 대시보드

SAgoge 학습 데이터와 SArena 벤치마크 (정답 + 모델 출력) 를 브라우저에서 눈으로 확인한다. 표준 라이브러리만 쓴다 (설치 없음).

## 실행

```bash
bash run.sh                 # 서버 띄우기 (포트 8790, 127.0.0.1 만)
# 노트북에서
ssh -L 8790:localhost:8790 <서버>   →  http://localhost:8790
```

끌 때는 `kill $(cut -d' ' -f2 data/server.pid)`.

## 화면

- **SAgoge 학습 데이터**: 종류 (아이콘 · 일러스트) × 과제 (text2svg · img2svg) × stage. img2svg 는 입력 그림과 정답 SVG 를 나란히 보여 준다. 학습에 쓴 문항 (s2_icon · s8_copy 50K) 은 SAgoge-train, 나머지는 SAgoge-others 로 표시한다.
- **SArena 벤치마크 · 모델 출력**: 문항마다 정답 그림 · 지시문 · 캡션, 그리고 체크한 모델들의 출력 그림을 가로로 나열한다. 점수표는 eval_runs/*/<종류>/result.json 에서 읽고, 열 머리를 누르면 정렬된다. "실패 있는 문항만" 으로 출력 그림이 없는 문항을 모아 본다. 그림을 누르면 크게 보기 + SVG 원문 (plan 포함).

## 데이터

- `data/` → `/DATA/jeongmin/svg/data/svgdata_dash` (심볼릭 링크, git 제외). `build_sagoge.py` 가 SAgoge 원본에서 묶음마다 3K 를 고정 씨앗 (seed 0) 으로 뽑아 둔 것.
  - 다시 뽑기: `python3 build_sagoge.py --bench icon --task text2svg --stage stage1 --n 3000`
- SArena 는 저자 수정판 `/DATA/jeongmin/svg/data/SArena_v2/zip` 을 읽는다. 일러스트 text2svg 정답은 `text2svg_references/` (img2svg 그림과 다른 384개를 바로잡은 것).
- 모델 출력은 `/DATA/jeongmin/svg/eval_runs/<이름>/<종류>/<과제>/images/{id}.png`. result.json 에 `dirs` 가 있으면 그 폴더를 쓴다 (CTRL-S 는 outputs/ctrls_eval 아래).

## 파일

| 파일 | 하는 일 |
|---|---|
| `server.py` | HTTP 서버: 화면 · API · /DATA 아래 그림 파일 |
| `web/index.html` | 화면 하나 (탭 두 개) |
| `build_sagoge.py` | SAgoge 표본 뽑기 (한 번) |
| `run.sh` | 서버 띄우기 |
