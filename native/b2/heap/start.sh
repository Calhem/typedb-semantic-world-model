#!/bin/sh
# start.sh: the disposable server for the comparative memory run (LABS-1.085): TypeDB 3.14.1, 2.5 GiB limit and no
# swap, the heap probe preloaded, its own volume. Port 1740 (driver), 8011 (HTTP). Never the retained server.
#   HEAPPROBE=<path to heapprobe.so built from heapprobe.c> sh native/b2/heap/start.sh
# Build the probe (aarch64 Linux, glibc) e.g. in a throwaway gcc container:
#   docker run --rm -v "$PWD/native/b2/heap:/s" gcc:13 gcc -O2 -shared -fPIC -o /s/heapprobe.so /s/heapprobe.c -lpthread
set -e
D=${DOCKER:-docker}
python3 -I "$(dirname "$0")/../membudget.py" --add 2.5 >/dev/null || { echo "over the memory budget"; exit 1; }
$D rm -f wm-b2-mem >/dev/null 2>&1 || true
$D run -d --name wm-b2-mem -p 127.0.0.1:1740:1729 -p 127.0.0.1:8011:8000 --memory 2560m --memory-swap 2560m \
  -v wm-b2-mem-data:/var/lib/typedb/data -v "$HEAPPROBE:/opt/heapprobe.so:ro" -e LD_PRELOAD=/opt/heapprobe.so \
  typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680 >/dev/null
echo started wm-b2-mem
