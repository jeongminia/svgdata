# svgdata

SAgoge 학습 데이터와 SArena 벤치마크를 브라우저에서 눈으로 확인하고, 실험에 쓸 데이터를 고르는 대시보드입니다.

## Views

| 탭 | 보여 주는 것 | 기능 |
|---|---|---|
| SAgoge | 지시문, 정답 SVG, 입력 그림 (img2svg) | 종류 · 과제 · stage 선택, 지시문 검색 |
| SArena | 정답 그림, 지시문, 모델별 출력, 점수표 | 모델 비교, 점수 정렬, 실패 문항만 보기 |
| 실험 데이터 고르기 | SAgoge 표본, 이름 붙인 그룹 | 조건으로 거르기, 카드를 눌러 담기, jsonl 로 저장 |
| 겹친 데이터 | SAgoge 와 SArena 에 같이 들어 있는 그림을 나란히 | 종류 · 겹친 방식별 개수, 학습에 쓴 것만 보기 |
| SVG 그려보기 | 붙여 넣은 SVG 코드의 렌더링 결과 | 고치는 대로 바로 다시 그리기, 문법 오류 위치, PNG 저장 |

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

## Exclude List

새 학습 데이터를 만들 때 `data/overlap/exclude/sagoge_overlap.jsonl` 의 `id` 에 있는 문항을 뺍니다. SArena 와 같은 그림인 SAgoge 생성 문항이 한 줄씩 있습니다. 편집 · 이해 데이터는 넣지 않았습니다.

| 항목 | 뜻 |
|---|---|
| `id` | `icon/text2svg_stage1_123` (학습 파일의 원본 id 와 같음) |
| `file` · `line` | SAgoge 원본 파일과 0부터 센 줄 번호 |
| `match` | `file` = PNG 파일이나 SVG 글자가 같음, `draw` = 그리면 같음 |
| `sarena` | 같은 그림인 SArena 문항 |

학습 파일의 id 에는 `#img448` 같은 글자가 붙기도 하므로 원본 id 부분만 떼어 비교합니다. `sarena_overlap.jsonl` 은 겹친 SArena 문항 목록입니다.
