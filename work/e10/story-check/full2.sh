#!/bin/sh
cd /d/Download/remake
FFXIV_SERVER_CHECKS_SKIP_WALK=1 FFXIV_SERVER_CHECKS_ONLY_STORY=1 work/e10/story-check/run.sh fullA 1 &
FFXIV_SERVER_CHECKS_SKIP_WALK=1 FFXIV_SERVER_CHECKS_ONLY_STORY=1 work/e10/story-check/run.sh fullB 1 &
wait
echo ALLDONE >> work/e10/story-check/logs/summary.txt
