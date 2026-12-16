#!/bin/sh
# start.sh [extra docker args]: a fresh throwaway server with the heap probe (2.5 GB cap, no swap).
D=${DOCKER:-docker}; HERE=$(cd "$(dirname "$0")" && pwd)
$D rm -f -v wm-e3-heap >/dev/null 2>&1; sleep 1
$D run -d --name wm-e3-heap -p 127.0.0.1:1739:1729 -p 127.0.0.1:8010:8000 --memory 2560m --memory-swap 2560m \
  -v "$HERE/heapprobe.so:/opt/heapprobe.so:ro" -e LD_PRELOAD=/opt/heapprobe.so "$@" \
  typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680 >/dev/null
