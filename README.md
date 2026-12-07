# svgdata

SAgoge 학습 데이터와 SArena 벤치마크를 브라우저에서 눈으로 확인하는 대시보드입니다.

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

두 탭 모두 그림을 누르면 크게 보기와 SVG 원문이 열립니다.

## Data

| 데이터 | 개수 | 경로 (`/DATA/jeongmin/svg/` 아래) |
|---|---|---|
| SAgoge 표본 | 묶음 6개 × 3K | `data/svgdata_dash` |
| SArena 아이콘 | 과제마다 6.0K | `data/SArena_v2/zip/Icon/generation` |
| SArena 일러스트 | 과제마다 2.0K | `data/SArena_v2/zip/illustration` |
| 모델 출력 · 점수 | 실험마다 다름 | `eval_runs` |

- SArena 는 저자 수정판을 씁니다. 일러스트 text2svg 의 정답은 `text2svg_references` 에서 읽습니다.
- `SAgoge-train` 표시는 아이콘 text2svg 의 s2-icon · s8-copy 학습 문항만 기준으로 합니다. 다른 묶음은 학습에 쓴 문항도 `SAgoge-others` 로 나옵니다.

## Rebuild Samples

표본을 다시 뽑을 때만 실행하고, 끝나면 서버를 다시 띄웁니다.

```bash
python3 -m preprocess.sample_sagoge --bench icon --task text2svg --stage stage1 --n 3000
```

## Structure

```
run.sh            서버 실행 · 재시작
server/           화면과 API 를 제공하는 서버
  app.py            주소 처리
  sagoge.py         SAgoge 표본 읽기
  sarena.py         SArena 문항 읽기
  runs.py           모델 출력 · 점수 읽기
web/              브라우저 화면
  index.html        화면 틀
  css/              모양
  js/               공통 · SAgoge 탭 · SArena 탭 · 시작
preprocess/       미리 한 번 실행하는 작업
  sample_sagoge.py  SAgoge 표본 뽑기
common/           함께 쓰는 경로 · 파일 읽기
data/             표본과 로그 (/DATA 링크, git 제외)
```
