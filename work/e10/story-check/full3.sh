#!/bin/sh
cd /d/Download/remake
for n in 1 2 3 4; do
FFXIV_SERVER_ROUTE_TRACE=1 FFXIV_SERVER_CHECKS_SKIP_WALK=1 work/e10/story-check/run3.sh fullsuite $n &
done
wait
echo ALLDONE3 >> work/e10/story-check/logs/summary.txt
