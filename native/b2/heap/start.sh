#!/bin/sh
# start.sh: the disposable server for the comparative memory run (LABS-1.085): TypeDB 3.14.1, 2.5 GiB limit and no
# swap, the heap probe preloaded, its own volume. Port 1740 (driver), 8011 (HTTP). Never the retained server.
# Starts only through expserver.py, which refuses unless the memory budget check passes and no other experiment
# server is running.
#   HEAPPROBE=<path to heapprobe.so built from heapprobe.c> sh native/b2/heap/start.sh
# Build the probe (aarch64 Linux, glibc) e.g. in a throwaway gcc container:
#   docker run --rm -v "$PWD/native/b2/heap:/s" gcc:13 gcc -O2 -shared -fPIC -o /s/heapprobe.so /s/heapprobe.c -lpthread
set -e
exec python3 -I "$(dirname "$0")/../expserver.py" start wm-b2-mem --gib 2.5 --port 1740 --http 8011 --heap "$HEAPPROBE"
