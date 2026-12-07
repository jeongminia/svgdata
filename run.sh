#!/bin/bash
# 대시보드 서버 띄우기. 이미 떠 있으면 먼저 끈다 (pid 파일 기준).
cd "$(dirname "$0")"; mkdir -p data; PORT=${1:-8790}
[ -f data/server.pid ] && kill $(cut -d' ' -f2 data/server.pid) 2>/dev/null; sleep 0.5
CUDA_VISIBLE_DEVICES= nohup python3 -m server.app --port $PORT > data/server.log 2>&1 &
PID=$!; echo "pid $PID" > data/server.pid
for i in $(seq 120); do          # 표본을 다 읽을 때까지 기다림
  ps -p $PID > /dev/null || { echo "실패"; cat data/server.log; exit 1; }
  curl -s -o /dev/null "localhost:$PORT/" && { echo "떠 있음: http://localhost:$PORT (pid $PID)"; exit 0; }
  sleep 1
done
echo "아직 응답이 없습니다: data/server.log 를 보세요"; exit 1
