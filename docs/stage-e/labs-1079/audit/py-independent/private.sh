#!/bin/sh
# Ensure the private disposable TypeDB (wm-e3a-perf-typedb, 127.0.0.1:18006/11735) is up, then run the command with
# WM_E3A_HTTP pointing at it. Prints the container's panic lines if it died during the command.
D=~/.docker/bin/docker
if [ "$($D inspect -f '{{.State.Running}}' wm-e3a-perf-typedb)" != "true" ]; then
  $D start wm-e3a-perf-typedb >/dev/null; for i in $(seq 1 30); do sleep 1; curl -s -m 2 -o /dev/null http://127.0.0.1:18006/ && break; done
fi
WM_E3A_HTTP=http://127.0.0.1:18006 "$@"; rc=$?
if [ "$($D inspect -f '{{.State.Running}}' wm-e3a-perf-typedb)" != "true" ]; then
  echo "PRIVATE SERVER DIED:"; $D logs --tail 8 wm-e3a-perf-typedb 2>&1 | grep -i "panic" ; fi
exit $rc
