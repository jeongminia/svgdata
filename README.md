# svgdata

SAgoge 학습 데이터와 SArena 벤치마크를 브라우저에서 눈으로 확인하는 대시보드입니다.

## Views

| 탭 | 보여 주는 것 | 기능 |
|---|---|---|
| ours300K | 우리 학습 데이터 300K (아이콘 100K · 일러스트 200K) 의 답과 SAgoge 원본 SVG 를 나란히 | 종류 · 과제 · train/val · 구간 (변환 뒤 path 수) 고르기, 바꿔 넣은 문항만 보기, 토큰 · path · 부품 · SSIM 정렬 |
| SAgoge | 지시문, 정답 SVG, 입력 그림 (img2svg) | 종류 · 과제 · stage 선택, 지시문 검색 |
| SArena | 정답 그림, 지시문, 모델별 출력, 점수표 | 모델 비교, 점수표 정렬, 실패 문항만 보기, 출력마다 고른 점수 적기 · 그 점수로 문항 정렬 |
| 겹친 데이터 | SAgoge 와 SArena 에 같이 들어 있는 그림을 나란히 | 종류 · 겹친 방식별 개수, 학습에 쓴 것만 보기 |
| SVG 그려보기 | 붙여 넣은 SVG 코드의 렌더링 결과 | 고치는 대로 바로 다시 그리기, 문법 오류 위치, PNG 저장 |

그림을 누르면 큰 그림과 SVG 원문이 열립니다.

SArena 탭의 문항별 점수는 `<출력 폴더>/item_scores.json` (`{문항 id: {DINO: …}}`) 이 있을 때만 나오고, 없으면 공란입니다. `tokens` 는 `output.jsonl` 의 생성 토큰 수입니다.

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

ours300K 탭은 `/DATA/jeongmin/svg/data/train300k` 를 색인으로 읽습니다. 데이터를 다시 만들면 `/DATA/jeongmin/envs/svgdata/bin/python -m preprocess.ours_index` 로 색인을 다시 만듭니다 (약 5분). 색인 뒤에 데이터 파일이 바뀌면 탭 위에 경고가 나옵니다.

## Exclude List

새 학습 데이터를 만들 때 `data/overlap/exclude/sagoge_overlap.jsonl` 의 `id` 에 있는 문항을 뺍니다. SArena 와 같은 그림인 SAgoge 생성 문항이 한 줄씩 있습니다. 편집 · 이해 데이터는 넣지 않았습니다.

| 항목 | 뜻 |
|---|---|
| `id` | `icon/text2svg_stage1_123` (학습 파일의 원본 id 와 같음) |
| `file` · `line` | SAgoge 원본 파일과 0부터 센 줄 번호 |
| `sarena` | 같은 그림인 SArena 문항과 겹친 방식: `file` = PNG 파일이나 SVG 글자가 같음, `draw` = 그리면 같음 |

학습 파일의 id 에는 `#img448` 같은 글자가 붙기도 하므로 원본 id 부분만 떼어 비교합니다. `sarena_overlap.jsonl` 은 겹친 SArena 문항 목록입니다.
