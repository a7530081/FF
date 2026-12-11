#!/bin/sh
# E25-C: generator + coverage for one configuration. usage: run_cov.sh <tag> [scenes-dir]
cd /d/Download/remake
P=work/original-client-study/venv/Scripts/python.exe
TAG=$1; SC=${2:-D:/Download/remake/data/original-client/quests/scenes}
E25C_SCENES=$SC $P -X utf8 -B work/e25c/tools/build_playable_e25c.py D:/Download/remake/work/e25c/out/gen-$TAG > work/e25c/out/gen-$TAG.log 2>&1 || { tail -5 work/e25c/out/gen-$TAG.log; exit 1; }
E25C_PLAYABLE=work/e25c/out/gen-$TAG/playable.json E25C_GEN=work/e25c/out/gen-$TAG E25C_COV_OUT=work/e25c/out/coverage-$TAG.json E25C_COV_MD=work/e25c/out/coverage-$TAG.md $P -X utf8 -B work/e25c/tools/quest_coverage_e25c.py | head -1
