#!/bin/bash
# 대시보드 서버 띄우기. 이미 떠 있으면 먼저 끈다 (pid 파일 기준).
cd "$(dirname "$0")"; mkdir -p data; PORT=${1:-8790}
[ -f data/server.pid ] && kill $(cut -d' ' -f2 data/server.pid) 2>/dev/null; sleep 0.5
CUDA_VISIBLE_DEVICES= nohup python3 -m server.app --port $PORT > data/server.log 2>&1 &
echo "pid $!" > data/server.pid; sleep 1; ps -p $! > /dev/null && echo "떠 있음: http://localhost:$PORT (pid $!)" || { echo "실패"; cat data/server.log; }
