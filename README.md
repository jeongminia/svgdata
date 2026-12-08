# svgdata

SAgoge 학습 데이터와 SArena 벤치마크를 브라우저에서 눈으로 확인하고, 실험에 쓸 데이터를 고르는 대시보드입니다.

## Quick Start

서버에서 실행합니다. 파이썬 표준 라이브러리만 쓰므로 설치할 것이 없습니다.

```bash
bash run.sh
```

노트북에서 포트를 연결한 뒤 http://localhost:8790 을 엽니다.

```bash
ssh -L 8790:localhost:8790 <서버>
```

## Views

| 탭 | 보여 주는 것 | 기능 |
|---|---|---|
| SAgoge | 지시문, 정답 SVG, 입력 그림 (img2svg) | 종류 · 과제 · stage 선택, 지시문 검색 |
| SArena | 정답 그림, 지시문, 모델별 출력, 점수표 | 모델 비교, 점수 정렬, 실패 문항만 보기 |
| 실험 데이터 고르기 | SAgoge 표본, 이름 붙인 그룹 | 조건으로 거르기, 카드를 눌러 담기, jsonl 로 저장 |
| 겹친 데이터 | SAgoge 와 SArena 에 같이 들어 있는 그림을 나란히 | 종류 · 겹친 방식별 개수, 학습에 쓴 것만 보기 |

보기 탭에서는 그림을, 고르기 탭에서는 "크게" 를 누르면 큰 그림과 SVG 원문이 열립니다.

## Data Selection

1. 그룹을 만들고 카드를 눌러 담습니다. 마우스로 끌면 사각형에 닿은 카드가 한꺼번에 담기고, Alt 를 누르고 끌면 빠집니다. 고른 것은 바로 저장됩니다.
2. "고른 것 저장 (jsonl)" 을 누르면 `data/select/<그룹 이름>_<번호>.jsonl` 이 만들어집니다.

한 줄에 `group, id, task, stage, line, split, n_el, instruction, image, svg` 가 들어갑니다. `id` 는 `drawing_svg` 의 학습 데이터와 같은 규칙입니다. SArena 는 평가 전용이라 고를 수 없습니다.

## Data

| 데이터 | 개수 | 경로 (`/DATA/jeongmin/svg/` 아래) |
|---|---|---|
| SAgoge 표본 | 묶음 6개 × 30K | `data/svgdata_dash` |
| SArena 아이콘 | 과제마다 6.0K | `data/SArena_v2/zip/Icon/generation` |
| SArena 일러스트 | 과제마다 2.0K | `data/SArena_v2/zip/illustration` |
| 모델 출력 · 점수 | 실험마다 다름 | `eval_runs` |

- SArena 는 저자 수정판을 씁니다. 일러스트 text2svg 의 정답은 `text2svg_references` 에서 읽습니다.
- `SAgoge-train` 은 이 서버의 학습 · 검증 목록에 한 번이라도 들어간 SVG 이고, 나머지가 `SAgoge-others` 입니다. 과제가 달라도 SVG 가 같으면 학습에 쓴 것으로 봅니다.
- 이 표시에는 scaleup 의 학습 목록이 들어 있지 않습니다. 겹친 데이터 탭에는 들어 있습니다.

## Rebuild Samples

표본을 다시 뽑을 때만 실행하고, 끝나면 서버를 다시 띄웁니다.

```bash
python3 -m preprocess.sample_sagoge --bench icon --task text2svg --stage stage1
python3 -m preprocess.mark_used    # 학습에 쓴 문항 표시
```

## Rebuild Overlap

겹친 데이터 탭의 파일을 다시 만들 때만 실행합니다. `overlap_near` 부터는 cairosvg · torch 가 있는 환경이 필요합니다.

```bash
python3 -m preprocess.overlap && python3 -m preprocess.overlap_report
for s in render text search report; do python -m preprocess.overlap_near $s; done
python -m preprocess.overlap_model scaleup <scaleup 학습 id 목록>
python -m preprocess.overlap_dash
for s in wide list; do python -m preprocess.overlap_exclude $s; done
```

| 겹친 방식 | 기준 |
|---|---|
| 파일 · SVG 글자가 같음 | PNG 파일이 같거나, 공백을 정리한 SVG 글자가 같음 |
| 그리면 같음 | 글자는 다르지만 224px 로 그리면 다른 픽셀 1% 이하 · 평균 색 차이 1 이하 |
| 편집 · 이해 데이터에만 있음 | SAgoge 생성 데이터에는 없고 편집 · 이해 데이터에 정답 SVG 가 그대로 있음 |

## Exclude List

새 학습 데이터를 만들 때 `data/overlap/exclude/sagoge_overlap.jsonl` 의 `id` 에 있는 문항을 뺍니다. SArena 와 같은 그림인 SAgoge 문항이 한 줄씩 있습니다.

| 항목 | 뜻 |
|---|---|
| `id` | 생성 문항은 `icon/text2svg_stage1_123` (학습 파일의 원본 id 와 같음), 편집 · 이해 문항은 `icon/edit/rotate_stage1_123` |
| `file` · `line` | SAgoge 원본 파일과 0부터 센 줄 번호 |
| `data` | `generation` · `edit` · `understanding` |
| `match` | `file` = PNG 파일이나 SVG 글자가 같음, `draw` = 그리면 같음 |
| `sarena` | 같은 그림인 SArena 문항 |

학습 파일의 id 에는 `#img448` 같은 글자가 붙기도 하므로 원본 id 부분만 떼어 비교합니다. `sarena_overlap.jsonl` 은 겹친 SArena 문항 목록입니다.

## Structure

```
run.sh            서버 실행 · 재시작
server/           화면과 API 를 제공하는 서버
  app.py            주소 처리
  sagoge.py         SAgoge 표본 읽기
  sarena.py         SArena 문항 읽기
  runs.py           모델 출력 · 점수 읽기
  select.py         고른 그룹 기록 · 저장
  overlap.py        겹친 그림 읽기 · 분류
web/              브라우저 화면
  index.html        화면 틀
  css/              모양
  js/               공통 · 탭별 화면 · 시작
preprocess/       미리 한 번 실행하는 작업
  sample_sagoge.py  SAgoge 표본 뽑기
  mark_used.py      학습에 쓴 문항 표시
  overlap.py        SArena 와 같은 PNG 찾기
  overlap_report.py SArena 와 겹친 문항 집계
  overlap_sheet.py  겹친 일러스트를 그림으로 모으기
  overlap_near.py   글자가 달라도 그리면 같은 문항 찾기 (render → text → search → report)
  overlap_model.py  모델 하나의 학습 목록에 들어간 SArena 그림 세기 · 나란히 그리기
  overlap_dash.py   겹친 데이터 탭에 쓸 파일 만들기
  overlap_exclude.py 학습에서 뺄 SAgoge 문항 목록 만들기 (wide → list)
common/           함께 쓰는 경로 · 파일 읽기
data/             표본 · 고른 기록 · 로그 (/DATA 링크, git 제외)
```
