#!/bin/sh
for i in 1 2 3; do FFXIV_SERVER_CHECKS_SKIP_WALK=1 FFXIV_SERVER_CHECKS_ONLY_STORY=1 work/e10/story-check/run.sh full $i; done
echo ALLDONE >> /d/Download/remake/work/e10/story-check/logs/summary.txt
